"""Okapi BM25 over the knowledge base, in memory.

The dense search misses exact identifiers (CERFA numbers, articles, acronyms
such as « VLS-TS ») and rare words; BM25 finds them. A few thousand passages:
a plain inverted index is enough, no extra dependency.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter, defaultdict
from typing import Dict, List, Sequence, Tuple

# Frequent French / English / Spanish words that carry no topic.
_STOPWORDS = frozenset(
    """
    le la les un une des de du d l au aux et ou en dans par pour sur avec sans ce cet cette ces
    mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs je tu il elle on nous vous ils
    elles me te se qui que quoi dont est sont etre ai as a avons avez ont fait faire peut peux puis
    pas ne plus tres si comment quel quelle quels quelles quand ou y
    the a an of to in on for with and or is are be do does can my your what how when where which
    el los las un una de del y o en por para con es son mi su que como
    """.split()
)
_TOKEN = re.compile(r"[^\W_]{2,}", re.UNICODE)


def tokenize(text: str) -> List[str]:
    """Lowercase, accent-free word tokens without stopwords."""
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return [t for t in _TOKEN.findall(text) if t not in _STOPWORDS]


class BM25:
    """Okapi BM25 (k1, b) over a fixed list of documents."""

    def __init__(self, documents: Sequence[str], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self._postings: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
        self._lengths: List[int] = []
        for doc_id, text in enumerate(documents):
            counts = Counter(tokenize(text))
            self._lengths.append(sum(counts.values()))
            for term, tf in counts.items():
                self._postings[term].append((doc_id, tf))
        n = max(len(self._lengths), 1)
        self._avg_len = (sum(self._lengths) / n) or 1.0
        self._idf = {
            term: math.log(1 + (n - len(posts) + 0.5) / (len(posts) + 0.5))
            for term, posts in self._postings.items()
        }

    def __len__(self) -> int:
        return len(self._lengths)

    def search(self, query: str, top_k: int) -> List[Tuple[int, float]]:
        """(document index, score) of the *top_k* best documents, best first."""
        scores: Dict[int, float] = defaultdict(float)
        for term in set(tokenize(query)):
            idf = self._idf.get(term)
            if idf is None:
                continue
            for doc_id, tf in self._postings[term]:
                norm = 1 - self.b + self.b * self._lengths[doc_id] / self._avg_len
                scores[doc_id] += idf * tf * (self.k1 + 1) / (tf + self.k1 * norm)
        return sorted(scores.items(), key=lambda item: item[1], reverse=True)[:top_k]


def rrf(rankings: Sequence[Sequence[int]], k: int = 60) -> List[int]:
    """Reciprocal Rank Fusion of several rankings (lists of document indexes)."""
    fused: Dict[int, float] = defaultdict(float)
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking):
            fused[doc_id] += 1.0 / (k + rank + 1)
    return sorted(fused, key=fused.__getitem__, reverse=True)
