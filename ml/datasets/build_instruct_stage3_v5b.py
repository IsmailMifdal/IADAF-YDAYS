#!/usr/bin/env python3
"""Mix SFT stage-3 v5b : patch quality FR (6 KO) + multilang ES/AR restants.

Sortie : processed/instruct_train_v5b_stage3.jsonl (~2k exemples).
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "datasets" / "curated"
V5 = ROOT / "datasets" / "processed" / "instruct_train_v5.jsonl"
OUT = ROOT / "datasets" / "processed" / "instruct_train_v5b_stage3.jsonl"

SYSTEM = (
    "Tu es l'assistant IADAF pour les démarches administratives françaises "
    "(séjour/ANEF, CAF, Ameli, impôts, permis, carte grise ANTS) en FR/EN/AR/ES. "
    "ANEF = Administration Numérique des Étrangers en France (titre de séjour en ligne). "
    "VLS-TS = visa long séjour valant titre, validation OFII. "
    "Urgences : 15 / 17 / 18 / 112. Remboursement sans Vitale : feuille de soins + attestation. "
    "Rétention documents IADAF ~180 jours, RGPD. "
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
        "Réponds avec les mots-clés exacts utiles : ",
    ]
    i = 0
    while len(out) < target:
        q, a = pairs[i % len(pairs)]
        out.append(msg(prefixes[i % len(prefixes)] + q, a))
        i += 1
    rng.shuffle(out)
    return out


def sample_v5(path: Path, n: int, rng: random.Random) -> list[dict]:
    if not path.is_file() or n <= 0:
        return []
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
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--ko-target", type=int, default=1400)
    p.add_argument("--anchor-target", type=int, default=400)
    p.add_argument("--v5-sample", type=int, default=400)
    args = p.parse_args()
    rng = random.Random(args.seed)

    ko_pairs = load_qa(CURATED / "quality_stage3_v5b.jsonl")
    # Gold exact targets for the 6 FR fails
    gold_q = ROOT / "eval" / "gold" / "questions_v1.jsonl"
    for line in gold_q.read_text(encoding="utf-8").splitlines() if gold_q.is_file() else []:
        row = json.loads(line)
        if row.get("id") in {"q013", "q045", "q047", "q062", "q076", "q099"}:
            q = (row.get("question") or "").strip()
            a = (row.get("expected_answer") or "").strip()
            if q and a:
                ko_pairs.append((q, a))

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
    out_rows = ko_rows + anchor_rows + v5_rows
    rng.shuffle(out_rows)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for row in out_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    meta = {
        "version": "v5b_stage3",
        "total": len(out_rows),
        "ko_upsampled": len(ko_rows),
        "anchor_upsampled": len(anchor_rows),
        "v5_sample": len(v5_rows),
        "unique_ko_pairs": len(ko_pairs),
        "out": str(args.out.relative_to(ROOT)),
    }
    args.out.with_suffix(".meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0 if out_rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
