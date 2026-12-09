#!/usr/bin/env python3
"""Retrieval benchmark for the ai-service RAG: embedders, BM25, fusion, rerankers.

Runs inside the ai-service image (same code, same libraries):

  docker run --rm -v <repo>/ai-service:/app:ro -v <repo>/ml/eval:/eval:ro \
      -v iadaf-ydays_ai_model_cache:/home/app/.cache -v <out>:/out \
      iadaf-ydays-ai-service python /eval/bench_retrieval.py

Questions: the 108 gold questions (keywords expected in the answer) and the
multilang matrix (FR/EN/ES/AR variants, scored on the French keywords: the
corpus is French). Metric: share of expected keywords present in the context
the model would receive (top passages up to 4,500 characters, as
rag_service.prepare builds it), and in the top 8 passages.

Two corpora:
* ``honest``: without quality_v3_patches.json and faq.json. The patches
  restate gold questions; with them, retrieval looks perfect on the gold.
* ``full``: the production corpus.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np

sys.path.insert(0, "/app")
from app.services.bm25 import BM25, rrf  # noqa: E402
from app.services.rag_service import _DATA_DIR, RAGService  # noqa: E402

GOLD = Path("/eval/gold")
CACHE = Path("/home/app/.cache/iadaf-bench")
MAX_CHARS = 4500
TOP_K = 8
POOL = 40

EMBEDDERS = {
    "minilm": ("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", "", ""),
    "e5-small": ("intfloat/multilingual-e5-small", "query: ", "passage: "),
    "e5-base": ("intfloat/multilingual-e5-base", "query: ", "passage: "),
    "bge-m3": ("BAAI/bge-m3", "", ""),
}
RERANKERS = {
    "mmarco-minilm": "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
    "bge-rr-m3": "BAAI/bge-reranker-v2-m3",
}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def load_passages(honest: bool):
    out = []
    for f in sorted(_DATA_DIR.glob("*.json")):
        if honest and f.name in ("quality_v3_patches.json", "faq.json"):
            continue
        out += RAGService._json_to_passages(json.loads(f.read_text(encoding="utf-8")), source=f.name)
    return out


def load_questions():
    qs = []
    for line in (GOLD / "questions_v1.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("must_refuse") or not r.get("expected_keywords"):
            continue
        qs.append({"set": f"gold_{'fr' if r['lang'] == 'fr' else 'xx'}", "q": r["question"], "kw": r["expected_keywords"]})
    for el in json.loads((GOLD / "multilang_matrix.json").read_text(encoding="utf-8")):
        if el.get("must_refuse"):
            continue
        fr_kw = (el["variants"].get("FR") or {}).get("expect_keywords") or []
        for lang, v in el["variants"].items():
            if fr_kw and v.get("question"):
                qs.append({"set": f"ml_{lang.lower()}", "q": v["question"], "kw": fr_kw})
    return qs


def context(passages, order):
    """The context prepare() would build from passages in this order."""
    blocks, size = [], 0
    for i in order:
        text = passages[i].text
        if size + len(text) > MAX_CHARS and blocks:
            break
        blocks.append(text)
        size += len(text)
    return "\n".join(blocks)


def recall(text: str, kws) -> float:
    t = norm(text)
    return sum(norm(k) in t for k in kws) / len(kws)


class Dense:
    def __init__(self, key, passages, corpus_tag):
        from sentence_transformers import SentenceTransformer

        name, self.qp, pp = EMBEDDERS[key]
        self.model = SentenceTransformer(name, device="cpu")
        self._qcache, self.encode_ms = {}, []
        texts = [pp + p.text for p in passages]
        h = hashlib.sha256((name + corpus_tag + "".join(texts)).encode()).hexdigest()[:16]
        f = CACHE / f"{key}-{h}.npy"
        if f.exists():
            self.emb = np.load(f)
        else:
            t0 = time.perf_counter()
            self.emb = self.model.encode(texts, normalize_embeddings=True, batch_size=16, show_progress_bar=False)
            CACHE.mkdir(parents=True, exist_ok=True)
            np.save(f, self.emb)
            print(f"  [{key}] corpus encoded in {time.perf_counter() - t0:.0f}s", flush=True)

    def vec(self, q):
        """Query vector; the time to encode it is kept for the latency report."""
        if q not in self._qcache:
            t0 = time.perf_counter()
            self._qcache[q] = self.model.encode([self.qp + q], normalize_embeddings=True)[0]
            self.encode_ms.append((time.perf_counter() - t0) * 1000)
        return self._qcache[q]

    def rank(self, q, n):
        return list(np.argsort(-(self.emb @ self.vec(q)))[:n])


class FakeCollection:
    """Chroma-like query() over a Dense index: runs the current _retrieve()."""

    def __init__(self, dense, passages):
        self.dense, self.passages = dense, passages

    def count(self):
        return len(self.passages)

    def query(self, query_embeddings, n_results, include):
        order = list(np.argsort(-(self.dense.emb @ np.array(query_embeddings[0])))[:n_results])
        return {"documents": [[self.passages[i].text for i in order]],
                "metadatas": [[{"source": self.passages[i].source, "title": self.passages[i].title} for i in order]]}


def current_pipeline(dense, passages):
    svc = RAGService()
    svc._collection = FakeCollection(dense, passages)

    class _Emb:
        def encode(self, texts, normalize_embeddings=True):
            return np.array([dense.vec(t) for t in texts])

    svc._embedder = _Emb()
    index = {p.text: i for i, p in enumerate(passages)}
    return lambda q: [index[p.text] for p in svc._retrieve(q)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--embedders", default="minilm,e5-small,e5-base,bge-m3")
    ap.add_argument("--rerankers", default="mmarco-minilm,bge-rr-m3")
    ap.add_argument("--corpora", default="honest")
    ap.add_argument("--rerank-with", default="e5-base,bge-m3", help="embedders whose hybrid gets the rerankers")
    ap.add_argument("--out", default="/out/bench_retrieval.json")
    a = ap.parse_args()
    questions = load_questions()
    print(f"{len(questions)} questions", flush=True)
    results = {}
    rerankers = {}
    from sentence_transformers import CrossEncoder

    for key in [r for r in a.rerankers.split(",") if r and r != "none"]:
        rerankers[key] = CrossEncoder(RERANKERS[key], device="cpu", max_length=512)

    for corpus in a.corpora.split(","):
        passages = load_passages(corpus == "honest")
        bm25 = BM25([p.text for p in passages])
        print(f"== corpus {corpus}: {len(passages)} passages", flush=True)
        pipelines = {"bm25": lambda q: [i for i, _ in bm25.search(q, POOL)]}
        dense_by_key = {}
        for key in [e for e in a.embedders.split(",") if e]:
            dense = Dense(key, passages, corpus)
            dense_by_key[key] = dense
            for item in questions:  # encode every query once, timed
                dense.vec(item["q"])
            pipelines[f"{key}/dense"] = (lambda d: lambda q: d.rank(q, POOL))(dense)
            pipelines[f"{key}/current"] = current_pipeline(dense, passages)
            pipelines[f"{key}/hybrid"] = (lambda d: lambda q: rrf([[i for i, _ in bm25.search(q, POOL)], d.rank(q, POOL)]))(dense)
            for rk, model in (rerankers.items() if key in a.rerank_with.split(",") else []):
                def rr(q, d=dense, m=model):
                    cand = rrf([[i for i, _ in bm25.search(q, POOL)], d.rank(q, POOL)])[:30]
                    scores = m.predict([(q, passages[i].text[:2000]) for i in cand], batch_size=16)
                    return [cand[j] for j in np.argsort(-np.asarray(scores))]
                pipelines[f"{key}/hybrid+{rk}"] = rr
        for name, fn in pipelines.items():
            per_set, times = {}, []
            for item in questions:
                t0 = time.perf_counter()
                order = list(fn(item["q"]))
                times.append(time.perf_counter() - t0)
                ctx = recall(context(passages, order), item["kw"])
                top = recall("\n".join(passages[i].text for i in order[:TOP_K]), item["kw"])
                s = per_set.setdefault(item["set"], {"ctx": [], "top8": []})
                s["ctx"].append(ctx)
                s["top8"].append(top)
            row = {k: {"n": len(v["ctx"]), "ctx": round(statistics.mean(v["ctx"]), 3), "top8": round(statistics.mean(v["top8"]), 3)}
                   for k, v in sorted(per_set.items())}
            allc = [x for v in per_set.values() for x in v["ctx"]]
            row["ALL"] = {"ctx": round(statistics.mean(allc), 3)}
            # Query encoding is cached across pipelines of one embedder: add
            # its median back so each pipeline shows its full cost.
            emb_key = name.split("/")[0]
            enc = statistics.median(dense_by_key[emb_key].encode_ms) if emb_key in dense_by_key else 0.0
            row["query_encode_ms_p50"] = round(enc, 1)
            row["latency_ms_p50"] = round(statistics.median(times) * 1000, 1)
            row["latency_ms_p95"] = round(sorted(times)[int(0.95 * len(times)) - 1] * 1000, 1)
            results[f"{corpus}:{name}"] = row
            sets = " ".join(f"{k}={v['ctx']:.2f}" for k, v in row.items() if isinstance(v, dict) and k != "ALL")
            print(f"{corpus:6s} {name:28s} ALL={row['ALL']['ctx']:.3f} | {sets} | {row['latency_ms_p50']}ms p50 (+{row['query_encode_ms_p50']}ms encode)", flush=True)
    Path(a.out).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written", a.out)


if __name__ == "__main__":
    main()
