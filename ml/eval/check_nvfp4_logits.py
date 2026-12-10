"""Check a quantized engine against the BF16 merged model, token by token.

TensorRT-LLM issue #14154 reports wrong nvfp4_gemm outputs on some sm_120
cards. This script tells a healthy 4-bit engine (small, spread-out drift)
from a broken kernel (top-1 agreement near chance). The same measure on the
GGUF (llama.cpp) gives a reference for what "normal" 4/5-bit drift is.

  capture --name trt   : greedy-decode prompts on the running TRT server
                         (port 8000), keep per-token logprobs -> <out>/trt.json
  capture --name gguf_q5 --url http://127.0.0.1:8090 : same on llama-server
  compare [--names trt gguf_q5] : teacher-force each engine's tokens through
                         the BF16 model (GPU + CPU offload; stop the servers
                         first) -> <out>/compare_<name>.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Re-merge from lora_v5b + base if missing (merge_lora_streaming.py).
BF16 = ROOT / "artifacts" / "merged_v5b_stage3b"
N_TOKENS = 64


def prompts(n: int) -> list[str]:
    out: list[str] = []
    gold = ROOT / "eval" / "gold" / "questions_v1.jsonl"
    for line in gold.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line)["question"])
    fr = out[:: max(1, len(out) // (n // 2))][: n // 2]
    other: list[str] = []
    matrix = json.loads((ROOT / "eval" / "gold" / "multilang_matrix.json").read_text(encoding="utf-8"))
    for element in matrix:
        for lang, variant in (element.get("variants") or {}).items():
            if lang != "fr" and (variant or {}).get("question"):
                other.append(variant["question"])
    other = other[:: max(1, len(other) // (n - len(fr)))][: n - len(fr)]
    return fr + other


def prompt_ids(tok, question: str) -> list[int]:
    system = (BF16 / "SYSTEM_PROMPT.txt").read_text(encoding="utf-8").strip()
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    text = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
    # The template already starts with <s>.
    return list(tok(text, add_special_tokens=False)["input_ids"])


def _logprobs(choice: dict) -> list[float | None]:
    lp = choice.get("logprobs") or {}
    if lp.get("token_logprobs") is not None:  # OpenAI legacy (TRT-LLM)
        return list(lp["token_logprobs"])
    if lp.get("content") is not None:  # llama.cpp
        return [c.get("logprob") for c in lp["content"]]
    return []


def capture(out: Path, url: str, model: str, n: int, name: str) -> None:
    reuse = out / "trt.json"
    if name != "trt" and reuse.is_file():
        # Same token ids as the TRT capture; also needs no tokenizer (the
        # Windows venv's transformers cannot load the Ministral 3 one).
        items = [(r["question"], r["prompt_ids"]) for r in json.loads(reuse.read_text(encoding="utf-8"))]
    else:
        from transformers import AutoTokenizer

        tok = AutoTokenizer.from_pretrained(BF16)
        items = [(q, prompt_ids(tok, q)) for q in prompts(n)]
    rows = []
    for q, ids in items:
        body = {
            "model": model,
            "prompt": ids,
            "max_tokens": N_TOKENS,
            "temperature": 0,
            "logprobs": 5,
        }
        req = urllib.request.Request(
            f"{url}/v1/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer iadaf-dev-local-key"},
        )
        resp = json.load(urllib.request.urlopen(req, timeout=300))
        choice = resp["choices"][0]
        rows.append({"question": q, "prompt_ids": ids, "text": choice["text"], "token_logprobs": _logprobs(choice)})
        print(f"[{len(rows)}] {q[:50]!r} -> {choice['text'][:60]!r}", flush=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


def score(rows: list[dict], model, tok) -> dict:
    import torch

    agree = total = 0
    conf = [0, 0]
    conf_first = [0, 0]
    in5 = [0, 0]
    examples: list[dict] = []
    pairs: list[tuple[float, float]] = []
    first_div: list[int] = []
    per_prompt = []
    for r in rows:
        gen = tok(r["text"], add_special_tokens=False)["input_ids"]
        eng_lp = r["token_logprobs"] or []
        k = min(len(gen), len(eng_lp)) if eng_lp else len(gen)
        gen = gen[:k]
        ids = torch.tensor([r["prompt_ids"] + gen], device=model.device)
        with torch.no_grad():
            logits = model(ids).logits[0].float()
        logp = torch.log_softmax(logits, dim=-1)
        start = len(r["prompt_ids"]) - 1
        a = 0
        div = None
        for i, t in enumerate(gen):
            row = logp[start + i]
            top1 = int(row.argmax())
            ok = top1 == t
            a += ok
            # Where BF16 is confident, a healthy 4-bit engine almost always
            # picks the same token; a broken GEMM does not.
            if math.exp(float(row[top1])) > 0.5:
                conf[0] += ok
                conf[1] += 1
                if i == 0:
                    conf_first[0] += ok
                    conf_first[1] += 1
            top5 = row.topk(5).indices.tolist()
            in5[0] += t in top5
            in5[1] += 1
            if i == 0 and len(examples) < 12:
                examples.append(
                    {
                        "q": r["question"][:40],
                        "engine_token": tok.decode([t]),
                        "engine_lp": eng_lp[i] if i < len(eng_lp) else None,
                        "bf16_lp_of_engine_token": round(float(row[t]), 3),
                        "bf16_top3": [(tok.decode([j]), round(float(row[j]), 3)) for j in top5[:3]],
                    }
                )
            if not ok and div is None:
                div = i
            if i < len(eng_lp) and eng_lp[i] is not None:
                pairs.append((float(row[t]), float(eng_lp[i])))
        agree += a
        total += len(gen)
        first_div.append(div if div is not None else len(gen))
        per_prompt.append({"question": r["question"][:60], "agree": a, "n": len(gen), "first_divergence": div})
        print(f"{a}/{len(gen)} first_div={div} {r['question'][:50]!r}", flush=True)

    corr = mean_abs = None
    if pairs:
        xs = [p[0] for p in pairs]
        ys = [p[1] for p in pairs]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        cov = sum((x - mx) * (y - my) for x, y in pairs)
        corr = cov / (math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) or 1)
        mean_abs = sum(abs(x - y) for x, y in pairs) / len(pairs)
    conf_agree = conf[0] / max(conf[1], 1)
    return {
        "top1_agreement": agree / max(total, 1),
        "top1_agreement_where_bf16_confident": conf_agree,
        "confident_positions": conf[1],
        "first_token_agreement_where_bf16_confident": conf_first[0] / max(conf_first[1], 1),
        "confident_first_tokens": conf_first[1],
        "engine_token_in_bf16_top5": in5[0] / max(in5[1], 1),
        "tokens": total,
        "logprob_corr": corr,
        "mean_abs_logprob_diff": mean_abs,
        "mean_first_divergence": sum(first_div) / len(first_div),
        "per_prompt": per_prompt,
        "examples": examples,
    }


def compare(out: Path, names: list[str]) -> None:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(BF16)
    model = AutoModelForCausalLM.from_pretrained(
        BF16,
        dtype=torch.bfloat16,
        device_map="auto",
        max_memory={0: os.environ.get("MAX_GPU_MEM", "13GiB"), "cpu": os.environ.get("MAX_CPU_MEM", "26GiB")},
    ).eval()
    for name in names:
        path = out / f"{name}.json"
        if not path.is_file():
            print(f"skip {name}: no capture")
            continue
        print(f"=== {name}", flush=True)
        summary = score(json.loads(path.read_text(encoding="utf-8")), model, tok)
        (out / f"compare_{name}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps({k: v for k, v in summary.items() if k not in ("per_prompt", "examples")}, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["capture", "compare"])
    ap.add_argument("--out", type=Path, default=ROOT / "artifacts" / "results" / "current" / "nvfp4_logits_check")
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", default="iadaf_ministral3_14b_v5b_nvfp4_awq")
    ap.add_argument("--name", default="trt", help="capture file name")
    ap.add_argument("--names", nargs="+", default=["trt"], help="captures to compare")
    ap.add_argument("-n", type=int, default=24)
    a = ap.parse_args()
    if a.mode == "capture":
        capture(a.out, a.url, a.model, a.n, a.name)
    else:
        compare(a.out, a.names)
    return 0


if __name__ == "__main__":
    sys.exit(main())
