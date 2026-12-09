"""NLL of long official texts under an HF checkpoint (transformers, GPU + CPU
offload). Same texts as rope_ppl_check.py, so values compare with the TRT
runs. Settles whether a checkpoint's q/k layout matches transformers' RoPE:
the right layout gives a clearly lower NLL.

  python ml/eval/rope_ppl_hf.py --name base_raw --model ml/artifacts/base_models/...-text
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rope_ppl_check import OUT, texts  # noqa: E402


def main() -> int:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("-n", type=int, default=3)
    ap.add_argument("--chars", type=int, default=9000)
    a = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(a.model)
    model = AutoModelForCausalLM.from_pretrained(
        a.model,
        dtype=torch.bfloat16,
        device_map="auto",
        max_memory={0: os.environ.get("MAX_GPU_MEM", "14GiB"), "cpu": os.environ.get("MAX_CPU_MEM", "24GiB")},
    ).eval()
    res = []
    for t in texts(a.n, a.chars):
        ids = tok(t, return_tensors="pt").input_ids.to(model.device)
        with torch.no_grad():
            logits = model(ids).logits[0, :-1].float()
        lp = torch.log_softmax(logits, -1).gather(1, ids[0, 1:, None])[:, 0]
        lps = lp.tolist()
        q = len(lps) // 4 or 1
        quarters = [round(-sum(lps[i : i + q]) / len(lps[i : i + q]), 3) for i in range(0, q * 4, q)]
        m = -sum(lps) / len(lps)
        res.append({"tokens": len(lps), "nll": round(m, 4), "nll_by_quarter": quarters})
        print(f"tokens={len(lps)} nll={m:.4f} quarters={quarters}", flush=True)
    mean = sum(r["nll"] for r in res) / len(res)
    print(f"MEAN_NLL {a.name} = {mean:.4f}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"ppl_{a.name}.json").write_text(json.dumps({"name": a.name, "mean_nll": mean, "texts": res}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
