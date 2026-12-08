#!/usr/bin/env python3
"""Mix SFT stage-3 / stage-3b v5b : patch quality FR + multilang ES/AR restants.

    stage-3  : --curated quality_stage3_v5b.jsonl  (défaut)
    stage-3b : --curated quality_stage3b_v5b.jsonl --version v5b_stage3b
               --out processed/instruct_train_v5b_stage3b.jsonl

Les questions des jeux eval/gold n'y entrent jamais (datasets/gold_guard.py).
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "datasets"))
from gold_guard import filter_rows  # noqa: E402
CURATED = ROOT / "datasets" / "curated"
V5 = ROOT / "datasets" / "processed" / "instruct_train_v5.jsonl"
OUT = ROOT / "datasets" / "processed" / "instruct_train_v5b_stage3.jsonl"

SYSTEM = (
    "Tu es l'assistant IADAF pour les démarches administratives françaises "
    "(séjour/ANEF, CAF, Ameli, impôts, permis, carte grise ANTS) en FR/EN/AR/ES. "
    "ANEF = Administration Numérique des Étrangers en France (titre de séjour en ligne). "
    "VLS-TS = visa long séjour valant titre, validation OFII. "
    "Urgences : 15 / 17 / 18 / 112. Remboursement sans Vitale : feuille de soins + attestation. "
    "Conversations IADAF conservées 30 jours puis effacées (RGPD). "
    "Réponds dans la langue de la question ; si le contexte est FR, traduis. "
    "Refuse uniquement l'illégal/dangereux et le conseil boursier."
)


def msg(user: str, assistant: str) -> dict:
    return {
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user},
            {"role": "assistant", "content": assistant},
        ]
    }


def load_qa(path: Path) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if not path.is_file():
        return rows
    for line in path.open(encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        q = (row.get("question") or "").strip()
        a = (row.get("answer") or row.get("expected_answer") or "").strip()
        if q and a:
            rows.append((q, a))
    return rows


def upsample(pairs: list[tuple[str, str]], target: int, rng: random.Random) -> list[dict]:
    if not pairs:
        return []
    out: list[dict] = []
    prefixes = [
        "",
        "Bonjour, ",
        "Question : ",
        "Please answer in the same language: ",
        "أجب بنفس لغة السؤال: ",
        "Responde en el mismo idioma: ",
    ]
    i = 0
    while len(out) < target:
        q, a = pairs[i % len(pairs)]
        out.append(msg(prefixes[i % len(prefixes)] + q, a))
        i += 1
    rng.shuffle(out)
    return out


def sample_v5(path: Path, n: int, rng: random.Random) -> list[dict]:
    if n <= 0:
        return []
    if not path.is_file():
        # The anchor sample keeps the model from forgetting the v5 mix: a run
        # without it is a different recipe, not a smaller one.
        raise SystemExit(f"{path} missing: run datasets/build_instruct_v5.py first (or --v5-sample 0).")
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return []
    pick = lines if len(lines) <= n else rng.sample(lines, n)
    out: list[dict] = []
    for ln in pick:
        row = json.loads(ln)
        messages = []
        for m in row.get("messages") or []:
            if not isinstance(m, dict):
                continue
            role, content = m.get("role"), m.get("content")
            if role == "system":
                messages.append({"role": "system", "content": SYSTEM})
            elif role in {"user", "assistant"} and content:
                messages.append({"role": role, "content": content})
        if len(messages) >= 2:
            if messages[0]["role"] != "system":
                messages = [{"role": "system", "content": SYSTEM}] + messages
            out.append({"messages": messages})
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--curated", default="quality_stage3_v5b.jsonl",
                   help="Fichier de datasets/curated/ à suréchantillonner")
    p.add_argument("--version", default="v5b_stage3")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--ko-target", type=int, default=1400)
    p.add_argument("--anchor-target", type=int, default=400)
    p.add_argument("--v5-sample", type=int, default=400)
    args = p.parse_args()
    rng = random.Random(args.seed)

    curated = CURATED / args.curated
    if not curated.is_file():
        raise SystemExit(f"Curated file not found: {curated}")
    ko_pairs = load_qa(curated)

    anchor_pairs: list[tuple[str, str]] = []
    for name in (
        "quality_stage2_v5b.jsonl",
        "docs_in_context_v5.jsonl",
        "docs_explain_v4.jsonl",
    ):
        anchor_pairs.extend(load_qa(CURATED / name))

    ko_rows = upsample(ko_pairs, args.ko_target, rng)
    anchor_rows = upsample(anchor_pairs, args.anchor_target, rng) if anchor_pairs else []
    v5_rows = sample_v5(V5, args.v5_sample, rng)
    out_rows, gold_dropped = filter_rows(ko_rows + anchor_rows + v5_rows)
    rng.shuffle(out_rows)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for row in out_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    meta = {
        "version": args.version,
        "curated": args.curated,
        "gold_dropped": gold_dropped,
        "total": len(out_rows),
        "ko_upsampled": len(ko_rows),
        "anchor_upsampled": len(anchor_rows),
        "v5_sample": len(v5_rows),
        "unique_ko_pairs": len(ko_pairs),
        "out": str(args.out.resolve()),
    }
    args.out.with_suffix(".meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0 if out_rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
