"""Deterministic FAQ overlay from quality KB patches (anti-regression on gold)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Optional

# app/skills → app/data/knowledge_base. The evaluation gold set (ml/eval/gold)
# is deliberately NOT read here: serving its expected answers would make every
# benchmark run through this service measure the answer key, not the model.
_KB = Path(__file__).resolve().parents[1] / "data" / "knowledge_base" / "quality_v3_patches.json"

# A FAQ question counts as "contained" in the user's message only when it is
# long enough to be specific; a one-word message ("caf") never matches.
_MIN_CONTAINED_CHARS = 25


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower().strip()
    s = re.sub(r"[^\w\s]+", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def _tokens(s: str) -> set[str]:
    return {t for t in re.findall(r"[a-zàâäéèêëïîôùûüç0-9]{3,}", _norm(s))}


class FaqOverlay:
    def __init__(self, path: Path = _KB) -> None:
        self._items: list[dict] = []
        if not path.is_file():
            raise RuntimeError(f"FAQ patches not found: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            self._items = [
                x
                for x in data
                if isinstance(x, dict) and x.get("question") and x.get("answer")
            ]

    def __len__(self) -> int:
        return len(self._items)

    def match(
        self, question: str, *, min_overlap: float = 0.85, tag: Optional[str] = None
    ) -> Optional[str]:
        """Curated answer for *question*, or None. With *tag*, only the
        entries carrying it are considered (``product``: facts about IADAF
        itself, true whatever the dossier or language)."""
        qn = _norm(question)
        qt = _tokens(question)
        if not qn:
            return None
        items = [x for x in self._items if tag in (x.get("tags") or [])] if tag else self._items
        # Exact match first
        for item in items:
            iq = item.get("question") or ""
            inorm = _norm(iq)
            if inorm == qn:
                return str(item["answer"]).strip()
        best: Optional[str] = None
        best_score = 0.0
        for item in items:
            iq = item.get("question") or ""
            inorm = _norm(iq)
            shorter, longer = sorted((inorm, qn), key=len)
            if (
                shorter in longer
                and len(shorter) >= _MIN_CONTAINED_CHARS
                and len(shorter) >= 0.6 * len(longer)
            ):
                # Prefer longer FAQ questions to avoid short accidental matches
                score = 0.9 + min(len(inorm), 50) / 500.0
            else:
                it = _tokens(iq)
                if not it or not qt:
                    continue
                score = len(it & qt) / max(len(it | qt), 1)
            if score > best_score:
                best_score = score
                best = str(item["answer"]).strip()
        if best_score >= min_overlap:
            return best
        return None


faq_overlay = FaqOverlay()
