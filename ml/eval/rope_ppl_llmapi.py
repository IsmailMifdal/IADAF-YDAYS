"""NLL of long official texts with the TRT-LLM LLM API (prompt logprobs).

trtllm-serve does not expose prompt logprobs, so this loads the NVFP4 model
in-process. Run in WSL with the TRT env sourced and no server on the GPU:
  python ml/eval/rope_ppl_llmapi.py --name original --model ~/models/...
The RoPE variant is whatever modeling_mistral.py currently contains; the
caller swaps it between runs.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rope_ppl_check import OUT, texts  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("-n", type=int, default=6)
    ap.add_argument("--chars", type=int, default=9000)
    ap.add_argument("--attn", default="TRTLLM", help="attention backend: TRTLLM or FLASHINFER")
    a = ap.parse_args()

    from tensorrt_llm import LLM, SamplingParams
    from tensorrt_llm.llmapi import KvCacheConfig

    llm = LLM(
        model=a.model,
        max_seq_len=8192,
        max_num_tokens=8192,
        max_batch_size=4,
        attn_backend=a.attn,
        # A reused prefix is not rescored, which prompt logprobs refuse.
        kv_cache_config=KvCacheConfig(free_gpu_memory_fraction=0.6, enable_block_reuse=False),
    )
    sp = SamplingParams(max_tokens=1, temperature=0.0, prompt_logprobs=1)
    res = []
    for t in texts(a.n, a.chars):
        out = llm.generate([t], sp)[0]
        pl = getattr(out, "prompt_logprobs", None) or getattr(out.outputs[0], "prompt_logprobs", None) or []
        if not pl:
            raise SystemExit("no prompt_logprobs returned")
        ids = out.prompt_token_ids
        if not res:
            print(f"debug len(pl)={len(pl)} len(ids)={len(ids)} pl[:3]={pl[:3]} ids[:4]={ids[:4]}", flush=True)
        lps = []
        # TRT-LLM: prompt_logprobs[i] scores prompt token i+1 (dict id -> Logprob,
        # top-k plus the actual token); the last entry has no next prompt token.
        for i, d in enumerate(pl[: len(ids) - 1]):
            if not d:
                continue
            v = d.get(ids[i + 1])
            if v is None:
                continue
            lps.append(v.logprob if hasattr(v, "logprob") else float(v))
        q = len(lps) // 4 or 1
        quarters = [round(-sum(lps[i : i + q]) / len(lps[i : i + q]), 3) for i in range(0, q * 4, q)]
        m = -sum(lps) / max(len(lps), 1)
        res.append({"tokens": len(lps), "nll": round(m, 4), "nll_by_quarter": quarters})
        print(f"tokens={len(lps)} nll={m:.4f} quarters={quarters}", flush=True)
    mean = sum(r["nll"] for r in res) / len(res)
    print(f"MEAN_NLL {a.name} = {mean:.4f}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"ppl_{a.name}.json").write_text(json.dumps({"name": a.name, "mean_nll": mean, "texts": res}, indent=1), encoding="utf-8")
    llm.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
