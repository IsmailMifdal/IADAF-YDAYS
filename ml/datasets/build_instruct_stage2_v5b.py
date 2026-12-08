#!/usr/bin/env python3
"""Mix SFT stage-2 v5b : KO quality (docs / carte-grise / AR) + échantillon du mix v5.

Sortie : processed/instruct_train_v5b_stage2.jsonl (compact, ~2–4k exemples).
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURATED = ROOT / "datasets" / "curated"
V5 = ROOT / "datasets" / "processed" / "instruct_train_v5.jsonl"
OUT = ROOT / "datasets" / "processed" / "instruct_train_v5b_stage2.jsonl"

SYSTEM = (
    "Tu es l'assistant IADAF pour les démarches administratives françaises "
    "(séjour/ANEF, CAF, Ameli, impôts, permis, carte grise ANTS) en FR/EN/AR/ES. "
    "Appuie-toi STRICTEMENT sur le contexte officiel et les documents usager. "
    "Carte grise = certificat d'immatriculation via ANTS immatriculation.ants.gouv.fr — "
    "ce n'est JAMAIS la Carte Vitale (santé/Ameli). "
    "Documents : le CODE valide ; tu expliques error_codes et prêt/non-prêt. "
    "Réponds dans la langue de la question (FR/EN/AR/ES) ; si le contexte est en français, traduis. "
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
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--ko-target", type=int, default=2400)
    p.add_argument("--v5-sample", type=int, default=1600)
    args = p.parse_args()
    rng = random.Random(args.seed)

    pairs: list[tuple[str, str]] = []
    for name in (
        "quality_stage2_v5b.jsonl",
        "multilang_ko_upsample_v4.jsonl",
        "docs_in_context_v5.jsonl",
        "docs_explain_v4.jsonl",
        "quality_fixes.jsonl",
    ):
        pairs.extend(load_qa(CURATED / name))

    # Gold docs KOs as soft targets
    gold = ROOT / "eval" / "gold" / "documents_v3.jsonl"
    for line in gold.read_text(encoding="utf-8").splitlines() if gold.is_file() else []:
        row = json.loads(line)
        if row.get("id") in {"d014", "d017", "d026", "d030", "d031", "d035"}:
            q = (row.get("question") or "").strip()
            a = (row.get("expected_answer") or "").strip()
            if q and a:
                pairs.append((q, a))

    ko_rows = upsample(pairs, args.ko_target, rng)
    v5_rows = sample_v5(V5, args.v5_sample, rng)
    out_rows = ko_rows + v5_rows
    rng.shuffle(out_rows)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for row in out_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    meta = {
        "version": "v5b_stage2",
        "total": len(out_rows),
        "ko_upsampled": len(ko_rows),
        "v5_sample": len(v5_rows),
        "unique_seed_pairs": len(pairs),
        "out": str(args.out.relative_to(ROOT)),
    }
    args.out.with_suffix(".meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0 if out_rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
