"""BM25, Reciprocal Rank Fusion and the hybrid _retrieve()."""

import numpy as np

from app.services import rag_service as rs
from app.services.bm25 import BM25, rrf, tokenize
from app.services.rag_service import Passage, RAGService

DOCS = [
    Passage("Titre de séjour — renouvellement\ncontenu: Déposez la demande sur l'ANEF 2 mois avant l'expiration.",
            "service_public.json", "Titre de séjour — renouvellement"),
    Passage("Carte Vitale — Présentation\ncontenu: La carte Vitale justifie vos droits à l'Assurance maladie.",
            "service_public.json", "Carte Vitale — Présentation"),
    Passage("Formulaire cerfa 12345*02\ncontenu: Demande d'aide au logement auprès de la CAF.",
            "service_public.json", "Formulaire cerfa 12345*02"),
    Passage("C'est quoi un VLS-TS ?\nanswer: Visa long séjour valant titre de séjour.",
            "quality_v3_patches.json", "C'est quoi un VLS-TS ?"),
]


def test_tokenize_drops_accents_case_and_stopwords():
    assert tokenize("Le Titre de SÉJOUR expire") == ["titre", "sejour", "expire"]


def test_bm25_finds_an_exact_identifier():
    index = BM25([p.text for p in DOCS])
    assert index.search("formulaire 12345", 2)[0][0] == 2


def test_bm25_unknown_words_return_nothing():
    assert BM25([p.text for p in DOCS]).search("zzz qqq", 3) == []


def test_rrf_rewards_agreement():
    # 1 is second in both lists: it beats 0 and 2, each first in one list only.
    assert rrf([[0, 1, 3], [2, 1, 3]])[0] == 1


class _Collection:
    """Stand-in for Chroma: query() ranks by a fixed dense order."""

    def __init__(self, dense_order):
        self.dense_order = dense_order

    def query(self, query_embeddings, n_results, include):
        return {"ids": [[f"kb-{i}" for i in self.dense_order[:n_results]]]}


class _Embedder:
    def encode(self, texts, normalize_embeddings=True):
        return np.zeros((len(texts), 4))


def _service(dense_order):
    svc = RAGService()
    svc._collection = _Collection(dense_order)
    svc._embedder = _Embedder()
    svc._passages = list(DOCS)
    svc._bm25 = BM25([f"{p.title}\n{p.text}" for p in DOCS])
    return svc


def test_lexical_hit_missed_by_dense_is_found():
    # Dense never returns the cerfa passage (2); BM25 does, and the fusion keeps it.
    svc = _service([1, 0, 3])
    titles = [p.title for p in svc._retrieve("cerfa 12345")]
    assert titles[0] == "Formulaire cerfa 12345*02"


def test_exact_curated_question_is_pinned_first():
    svc = _service([0, 1, 2, 3])
    assert svc._retrieve("C'est quoi un VLS-TS ?")[0].source == "quality_v3_patches.json"


def test_at_most_top_k_passages(monkeypatch):
    monkeypatch.setattr(rs, "_TOP_K", 2)
    assert len(_service([0, 1, 2, 3])._retrieve("titre de séjour carte vitale")) == 2


def test_reranker_reorders_the_candidates():
    svc = _service([0, 1, 2, 3])

    class _Reranker:
        def predict(self, pairs):
            # Prefer the Carte Vitale passage whatever the fusion said.
            return [1.0 if "Vitale" in text else 0.0 for _, text in pairs]

    svc._reranker = _Reranker()
    assert svc._retrieve("renouveler mon titre de séjour")[0].title == "Carte Vitale — Présentation"


def test_not_ready_without_passages():
    # A failed reindex leaves the collection but no passages: not ready.
    svc = RAGService()
    svc._collection, svc._embedder = _Collection([]), _Embedder()
    assert not svc.is_ready
    assert _service([0]).is_ready


def test_context_drops_metadata_lines_and_lists_only_used_sources():
    import asyncio

    svc = _service([0, 1, 2, 3])
    svc._passages[0] = Passage(
        "Titre de séjour — renouvellement\ncontenu: Déposez la demande sur l'ANEF.\n"
        "lien_officiel: https://www.service-public.gouv.fr/x\nsource: Service-Public.gouv.fr — DILA",
        "service_public.json", "Titre de séjour — renouvellement")
    svc._bm25 = BM25([f"{p.title}\n{p.text}" for p in svc._passages])
    messages, sources = asyncio.run(svc.prepare("renouvellement titre de séjour", "FR"))
    system = messages[0]["content"]
    assert "lien_officiel: https://www.service-public.gouv.fr/x" in system
    assert "source: Service-Public" not in system
    assert "Sois concis" in system
    assert sources and set(sources) <= {p.source for p in svc._passages}


def test_context_respects_its_budget(monkeypatch):
    import asyncio

    monkeypatch.setattr(rs, "_CONTEXT_CHARS", 150)
    svc = _service([0, 1, 2, 3])
    messages, _ = asyncio.run(svc.prepare("titre de séjour carte vitale cerfa", "FR"))
    context = messages[0]["content"].split("Contexte officiel :")[1]
    # First passage always kept; nothing beyond the budget after it.
    assert context.count("\n---\n") == 0
