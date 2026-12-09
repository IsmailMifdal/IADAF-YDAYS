#!/usr/bin/env python3
"""Mix SFT v5C: one run instead of the v5B chain (stage1 -> 2 -> 3 -> 3b).

v5B was trained in four continual stages on a base whose q/k were not
permuted for transformers' RoPE (see ml/PLAN_AMELIORATION_V5B.md §5). v5C
retrains once, from the corrected base, on:

  * the full v5 mix (processed/instruct_train_v5.jsonl, 32k rows), as is;
  * the curated fixes of stages 2, 3 and 3b plus the docs anchors, each pair
    repeated --repeats times with varied phrasings (not 1 400 copies of 18
    pairs as stage 3 did: a pair seen hundreds of times is memorised, and
    4-bit quantization erases memorised answers first).

Exact duplicates are removed and eval/gold questions never get in
(gold_guard). Training uses assistant-only loss (configs/model_v5c.yaml).

  python ml/datasets/build_instruct_v5c.py [--repeats 12]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datasets"))
from build_instruct_stage3_v5b import SYSTEM, load_qa, msg  # noqa: E402
from gold_guard import filter_rows  # noqa: E402

CURATED = ROOT / "datasets" / "curated"
V5 = ROOT / "datasets" / "processed" / "instruct_train_v5.jsonl"
OUT = ROOT / "datasets" / "processed" / "instruct_train_v5c.jsonl"

CURATED_FILES = (
    "quality_stage2_v5b.jsonl",
    "quality_stage3_v5b.jsonl",
    "quality_stage3b_v5b.jsonl",
    "docs_in_context_v5.jsonl",
    "docs_explain_v4.jsonl",
)

# Different openings so a fact is learnt, not one exact string.
PREFIXES = (
    "",
    "Bonjour, ",
    "Question : ",
    "J'ai une question : ",
    "Pouvez-vous m'expliquer : ",
    "Please answer in the same language: ",
    "Responde en el mismo idioma: ",
    "أجب بنفس لغة السؤال: ",
)
SUFFIXES = ("", " Merci.", " Merci d'avance !", " (réponse courte svp)")


def curated_rows(repeats: int, rng: random.Random) -> tuple[list[dict], int]:
    pairs: list[tuple[str, str]] = []
    for name in CURATED_FILES:
        pairs.extend(load_qa(CURATED / name))
    rows = []
    for q, a in pairs:
        variants = {(p, s) for p in PREFIXES for s in SUFFIXES}
        for p, s in rng.sample(sorted(variants), min(repeats, len(variants))):
            rows.append(msg(p + q + s, a))
    return rows, len(pairs)


def v5_rows(path: Path) -> list[dict]:
    if not path.is_file():
        raise SystemExit(
            f"{path} missing: hf download iadaf/datasets-v5 --repo-type dataset --local-dir ml/datasets "
            "(or rebuild with datasets/build_instruct_v5.py)"
        )
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if (row.get("messages") or [])[-1:] and row["messages"][-1].get("role") == "assistant":
                rows.append({"messages": row["messages"]})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--v5", type=Path, default=V5)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--repeats", type=int, default=12)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rng = random.Random(a.seed)

    base = v5_rows(a.v5)
    cur, n_pairs = curated_rows(a.repeats, rng)
    seen: set[str] = set()
    rows = []
    for r in base + cur:
        key = json.dumps([(m["role"], m["content"]) for m in r["messages"] if m["role"] != "system"], ensure_ascii=False)
        if key not in seen:
            seen.add(key)
            rows.append(r)
    dups = len(base) + len(cur) - len(rows)
    rows, gold_dropped = filter_rows(rows)
    rng.shuffle(rows)

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    meta = {
        "version": "v5c",
        "base_rows_v5": len(base),
        "curated_pairs": n_pairs,
        "curated_rows": len(cur),
        "repeats": a.repeats,
        "duplicates_removed": dups,
        "gold_dropped": gold_dropped,
        "total": len(rows),
        "curated_system": SYSTEM[:80] + "…",
        "out": str(a.out.resolve()),
        "note": "Single SFT run from the q/k-fixed base; assistant-only loss.",
    }
    a.out.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
