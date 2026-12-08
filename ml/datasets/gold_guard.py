#!/usr/bin/env python3
"""Keep the evaluation gold sets out of the training data.

A question of ``eval/gold`` that also appears in the SFT mix makes the eval
measure recall of the answer key, not the model: every score from such a run
is meaningless. This module is the single guard:

* ``train_qlora.py`` drops every training example whose user turn repeats a
  gold question (exactly, or wrapped in a prefix such as "Bonjour, ");
* run it on a dataset to audit it — exit code 1 when a leak is found::

      python ml/datasets/gold_guard.py ml/datasets/processed/instruct_train_v5.jsonl
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
GOLD_DIR = ROOT / "eval" / "gold"

# Shorter gold questions are only matched exactly: as substrings they would
# catch unrelated training questions.
_MIN_CONTAINED_CHARS = 20


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_gold_questions(gold_dir: Path = GOLD_DIR) -> set[str]:
    """Normalised questions of every gold set (``*.jsonl`` and the multilang matrix)."""
    questions: set[str] = set()
    for path in sorted(gold_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                q = json.loads(line).get("question")
                if q:
                    questions.add(norm(q))
    for path in sorted(gold_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for element in data if isinstance(data, list) else []:
            for variant in (element.get("variants") or {}).values():
                q = (variant or {}).get("question")
                if q:
                    questions.add(norm(q))
    questions.discard("")
    return questions


def user_texts(row: dict) -> Iterable[str]:
    """User turns of a chat row, or the ``question`` of a Q/A row."""
    for message in row.get("messages") or []:
        if isinstance(message, dict) and message.get("role") == "user":
            yield str(message.get("content") or "")
    if row.get("question"):
        yield str(row["question"])


def leaks(row: dict, gold: set[str]) -> bool:
    for text in user_texts(row):
        t = norm(text)
        if t in gold:
            return True
        if any(len(g) >= _MIN_CONTAINED_CHARS and g in t for g in gold):
            return True
    return False


def filter_rows(rows: list[dict], gold: set[str] | None = None) -> tuple[list[dict], int]:
    """Rows without gold questions, and how many were dropped."""
    gold = load_gold_questions() if gold is None else gold
    kept = [row for row in rows if not leaks(row, gold)]
    return kept, len(rows) - len(kept)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    gold = load_gold_questions()
    found = 0
    for name in argv:
        path = Path(name)
        rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        n = sum(1 for row in rows if leaks(row, gold))
        found += n
        print(f"{path}: {n} / {len(rows)} examples repeat a gold question")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
