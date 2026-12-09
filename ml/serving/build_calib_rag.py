#!/usr/bin/env python3
"""Build NVFP4 calibration conversations shaped like production prompts.

The first v5B NVFP4 export was calibrated on 128 short gold questions
(512 tokens max). Served prompts are long RAG prompts (system + ~4.5k chars
of official context + question) followed by a generated answer, so the
activation ranges seen at calibration did not match serving.

This script writes conversations from the training data (gold questions
excluded): 3 out of 4 get real RAG context from artifacts/rag_v3, as
eval/run_quality.py --with-rag builds them, and every one keeps its
assistant answer so the ranges of generated tokens are calibrated too.

Run on Windows (ml/.venv-eval has the RAG dependencies):
  python ml/serving/build_calib_rag.py [--n 256]
Then export in WSL with CALIB_FILE=ml/artifacts/calib/calib_rag.jsonl.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
sys.path.insert(0, str(ROOT / "datasets"))

from gold_guard import load_gold_questions, norm  # noqa: E402
from run_quality import SYSTEM_BASE, SYSTEM_RAG  # noqa: E402

TRAIN = ROOT / "datasets" / "processed" / "instruct_train_v3.jsonl"
OUT = ROOT / "artifacts" / "calib" / "calib_rag.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=256)
    ap.add_argument("--rag-share", type=float, default=0.75)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()

    gold = load_gold_questions()  # already normalised
    rows = []
    for line in TRAIN.read_text(encoding="utf-8").splitlines():
        msgs = json.loads(line).get("messages") or []
        user = next((m["content"] for m in msgs if m["role"] == "user"), "")
        answer = next((m["content"] for m in msgs if m["role"] == "assistant"), "")
        if user and answer and norm(user) not in gold and len(user) < 600:
            rows.append((user, answer))
    rng = random.Random(a.seed)
    rng.shuffle(rows)
    rows = rows[: a.n]

    from rag_local import LocalRag

    rag = LocalRag()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    n_rag = 0
    with a.out.open("w", encoding="utf-8") as f:
        for i, (question, answer) in enumerate(rows):
            if i < int(len(rows) * a.rag_share):
                ctx = rag.format_context(rag.retrieve(question, top_k=6))
                user = f"Contexte officiel :\n{ctx}\n\nQuestion usager : {question}"
                system = SYSTEM_RAG
                n_rag += 1
            else:
                user, system = question, SYSTEM_BASE
            msgs = [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
                {"role": "assistant", "content": answer},
            ]
            f.write(json.dumps({"messages": msgs}, ensure_ascii=False) + "\n")
    print(f"{len(rows)} conversations ({n_rag} with RAG context) -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
