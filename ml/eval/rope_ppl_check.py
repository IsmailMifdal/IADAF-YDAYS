"""Mean negative log-likelihood of long official texts under a served engine.

Used to settle which RoPE layout TRT-LLM must apply to Ministral 3 (HF
format): the engine whose attention matches the trained model gives a
clearly lower NLL on long real text, independently of the eval noise.

  python ml/eval/rope_ppl_check.py --name original     # server on :8000
  python ml/eval/rope_ppl_check.py --name neox
Texts: passages of artifacts/rag_v3 (official pages), concatenated per
document up to ~--chars characters, fixed seed.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "results" / "current" / "nvfp4_logits_check"


def texts(n: int, chars: int, seed: int = 7) -> list[str]:
    passages = []
    pfile = ROOT / "artifacts" / "rag_v3" / "passages.jsonl"
    for line in pfile.read_text(encoding="utf-8").splitlines():
        if line.strip():
            p = json.loads(line)
            passages.append(p.get("text") or p.get("content") or "")
    rng = random.Random(seed)
    rng.shuffle(passages)
    out, cur = [], ""
    for p in passages:
        if len(p) < 200:
            continue
        cur += p + "\n\n"
        if len(cur) >= chars:
            out.append(cur[:chars])
            cur = ""
            if len(out) == n:
                break
    return out


def nll(client: httpx.Client, url: str, model: str, text: str) -> tuple[float, int, list[float]]:
    r = client.post(
        f"{url}/v1/completions",
        json={"model": model, "prompt": text, "max_tokens": 1, "temperature": 0, "prompt_logprobs": 0, "echo": True, "logprobs": 0},
    )
    r.raise_for_status()
    choice = r.json()["choices"][0]
    lps: list[float] = []
    pl = choice.get("prompt_logprobs")
    if pl:
        for item in pl:
            if isinstance(item, dict) and item:
                v = next(iter(item.values()))
                lps.append(v["logprob"] if isinstance(v, dict) else float(v))
    elif choice.get("logprobs") and choice["logprobs"].get("token_logprobs"):
        lps = [x for x in choice["logprobs"]["token_logprobs"] if x is not None]
    if not lps:
        raise SystemExit(f"no prompt logprobs in response: {json.dumps(choice)[:500]}")
    return -sum(lps) / len(lps), len(lps), lps


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--model", default="iadaf_ministral3_14b_v5b_nvfp4_awq")
    ap.add_argument("-n", type=int, default=6)
    ap.add_argument("--chars", type=int, default=9000)
    a = ap.parse_args()
    res = []
    with httpx.Client(timeout=300) as c:
        for t in texts(a.n, a.chars):
            m, k, lps = nll(c, a.url, a.model, t)
            # NLL by position bucket: a RoPE mismatch hurts more as distance grows.
            q = len(lps) // 4 or 1
            buckets = [round(-sum(lps[i : i + q]) / len(lps[i : i + q]), 3) for i in range(0, q * 4, q)]
            res.append({"tokens": k, "nll": round(m, 4), "nll_by_quarter": buckets})
            print(f"tokens={k} nll={m:.4f} quarters={buckets}", flush=True)
    mean = sum(r["nll"] for r in res) / len(res)
    print(f"MEAN_NLL {a.name} = {mean:.4f}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"ppl_{a.name}.json").write_text(json.dumps({"name": a.name, "mean_nll": mean, "texts": res}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
