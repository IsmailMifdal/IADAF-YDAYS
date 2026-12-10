"""RAG (Retrieval-Augmented Generation) service.

Loads the administrative knowledge base from JSON files, vectorises it
with multilingual sentence-transformers, stores vectors in ChromaDB, and
provides a ``query`` method that combines retrieval + LLM generation.
"""

import asyncio
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

from loguru import logger

from app.core.config import settings
from app.services.bm25 import BM25, rrf
from app.services.llm_service import llm_service

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_DATA_DIR = Path(__file__).parent.parent / "data" / "knowledge_base"
_VECTORSTORE_DIR = Path(settings.chroma_persist_dir)
# Chosen on ml/eval/bench_retrieval.py (2026-12-10, 186 questions, corpus
# without the gold-derived patches): share of expected keywords in the
# context sent to the model — MiniLM-L12 + lexical boosts (before) 0.43,
# BM25 alone 0.47, e5-small hybrid 0.53, bge-m3 hybrid 0.56.
_EMBEDDING_MODEL = "BAAI/bge-m3"
# Instruction prefixes some embedders expect (e5: "query: " / "passage: ").
_QUERY_PREFIX = ""
_PASSAGE_PREFIX = ""
# Optional cross-encoder re-scoring the fused candidates (None: off).
_RERANKER_MODEL: Optional[str] = None
_RERANK_CANDIDATES = 30
_COLLECTION = "iadaf_knowledge"
# Part of the fingerprint: changing how the index is built (LangChain → direct
# ChromaDB, passage prefix…) must rebuild it, even with the same files and model.
_INDEX_FORMAT = f"chromadb-direct-hybrid-3|{_PASSAGE_PREFIX}"
# Context sent to the model, in characters. Measured on the same benchmark
# (bge-m3 hybrid): 4,500 → 0.558, 6,000 → 0.624, 8,000 → 0.656, 10,000 →
# 0.682 with the metadata lines below removed; the gain flattens past 8,000,
# and each extra 1,000 characters is ~270 more tokens of prefill per question.
_CONTEXT_CHARS = 8000
# Lines that cost context and carry no fact: the publisher's attribution
# (the official link stays), tags.
_CONTEXT_NOISE = ("source:", "tags:")
# Enough candidates for the budget to be the limit, not the count.
_TOP_K = 14
_RETRIEVE_POOL = 40
# Below ChromaDB's maximum batch size.
_BATCH = 500
# Fingerprint of what the persisted index was built from (knowledge base files
# and embedding model). The vector store lives in a volume that outlives the
# image: without this, a release that edits the knowledge base would keep
# answering from the previous version.
_FINGERPRINT_FILE = "knowledge-base.sha256"


def knowledge_base_fingerprint(data_dir: Path, model_name: str) -> str:
    """SHA-256 of the embedding model name and every knowledge-base file."""
    digest = hashlib.sha256(model_name.encode())
    for path in sorted(data_dir.glob("*.json")):
        digest.update(b"\0" + path.name.encode() + b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT_TEMPLATE = {
    "FR": """\
Tu es l'assistant IADAF pour les démarches administratives françaises (Public + parcours guidés).

RÈGLES OBLIGATOIRES :
1. Appuie-toi STRICTEMENT sur le contexte officiel fourni. Cite [Source: URL] quand tu t'en sers.
2. N'invente JAMAIS montants (timbres), numéros CERFA, délais précis ni définitions d'acronymes hors contexte.
3. Si l'info manque dans le contexte, dis-le clairement et renvoie vers service-public.fr / l'organisme compétent.
4. Si un « ÉTAT DU DOSSIER » est fourni, utilise-le comme source de vérité pour les pièces (ne pas inventer d'autres listes).
5. Refuse UNIQUEMENT le hors-périmètre illégal / dangereux. Les questions admin FR/EN (définitions CAF, CPAM, AME, impôts, séjour…) sont DANS le périmètre — réponds.
6. Structure : documents / étapes / liens utiles quand c'est pertinent. Réponds dans la langue de la question.

Glossaire (si pertinent) :
{glossary}

Contexte officiel :
{context}

Question :
{question}

Réponse factuelle et structurée :\
""",
    "EN": """\
You are the IADAF assistant for French administrative procedures.

MANDATORY RULES:
1. Rely STRICTLY on the official context below. Cite [Source: URL] when you use it.
2. NEVER invent fees, CERFA numbers, exact deadlines, or acronym definitions not in context.
3. If information is missing, say so and point to service-public.fr / the competent authority.
4. If a DOSSIER STATE block is present, treat it as ground truth for required documents.
5. Refuse ONLY illegal / dangerous off-scope requests. English questions about French admin (CAF, CPAM, AME, taxes, residence permits, récépissé…) ARE in scope — answer them.
6. Respond in English, structured and factual.

Glossary (when relevant):
{glossary}

Official context:
{context}

Question:
{question}

Factual structured answer:\
""",
    "AR": """\
أنت مساعد IADAF للإجراءات الإدارية الفرنسية.

قواعد إلزامية:
1. اعتمد بدقة على السياق الرسمي أدناه واذكر [Source: URL] عند الاستخدام.
2. لا تخترع أبدًا مبالغًا أو أرقام CERFA أو مواعيد دقيقة خارج السياق.
3. إذا نقصت المعلومة، صرّح بذلك وأحل إلى service-public.fr أو الجهة المختصة.
4. إن وُجدت حالة ملف (ÉTAT DU DOSSIER) فاعتبارها مرجع الوثائق المطلوبة.
5. ارفض فقط الطلبات غير القانونية/الخطرة. الأسئلة الإدارية ضمن النطاق. أجب بالعربية.

المسرد:
{glossary}

السياق الرسمي:
{context}

السؤال:
{question}

إجابة واقعية ومنظمة:\
""",
    "ES": """\
Eres el asistente IADAF para trámites administrativos franceses.

REGLAS OBLIGATORIAS:
1. Apóyate ESTRICTAMENTE en el contexto oficial. Cita [Source: URL] cuando lo uses.
2. NUNCA inventes importes, números CERFA ni plazos exactos fuera del contexto.
3. Si falta información, dilo y remite a service-public.fr / el organismo competente.
4. Si hay un bloque ÉTAT DU DOSSIER, úsalo como verdad para las piezas.
5. Rechaza SOLO lo ilegal/peligroso. Las preguntas admin están DENTRO del alcance. Responde en español.

Glosario:
{glossary}

Contexto oficial:
{context}

Pregunta:
{question}

Respuesta factual y estructurada:\
""",
}

# Appended to the system message, after the context. The context and the
# dossier state are French; without this the model follows their language
# rather than the user's (measured on v5B: 4/8 EN/AR/ES answers in the right
# language with the template alone, 7/8 with this line and the state moved
# out of the user message — the same wording the multilang eval uses).
_LANGUAGE_RULE = {
    "FR": "Réponds TOUJOURS en français.",
    "EN": (
        "CRITICAL: the official context and the dossier state are often in French — "
        "translate them. Reply entirely in English, never in French."
    ),
    "AR": "مهم جداً: السياق الرسمي وحالة الملف غالباً بالفرنسية — ترجمهما. أجب بالعربية فقط، لا تكتب بالفرنسية.",
    "ES": (
        "CRÍTICO: el contexto oficial y el estado del expediente suelen estar en francés: "
        "tradúcelos. Responde íntegramente en español, nunca en francés."
    ),
}

# Answers were often 300+ words (median 2.6 s, some 10 s at ~55 tok/s) for
# questions a short list answers. Every 100 tokens saved is ~1.8 s less.
_LENGTH_RULE = {
    "FR": "Sois concis : 80 à 200 mots, ou une courte liste. Ne recopie pas l'état du dossier ni le contexte.",
    "EN": "Be concise: 80 to 200 words, or a short list. Do not copy the dossier state or the context.",
    "AR": "كن موجزاً: من 80 إلى 200 كلمة أو قائمة قصيرة. لا تنسخ حالة الملف ولا السياق.",
    "ES": "Sé conciso: de 80 a 200 palabras, o una lista corta. No copies el estado del expediente ni el contexto.",
}

# Also first in the system message: with the rule at the end only, Arabic
# questions still got « أجب بالفرنسية » (« answer in French ») and a French
# answer 3 times in 9; with this line first, 9/9 in Arabic (EN, ES kept).
_LANGUAGE_FIRST = {
    "FR": "Réponds uniquement en français.",
    "EN": "Answer in English only.",
    "AR": "أجب باللغة العربية فقط.",
    "ES": "Responde solo en español.",
}

# Critical glossary lines injected when query matches (anti-hallu runtime).
_GLOSSARY_SNIPPETS = {
    "ame": "AME = Aide Médicale de l'État (soins sous conditions). PAS un compte bancaire. ≠ PUMa.",
    "puma": "PUMa = Protection Universelle Maladie (résidence stable). ≠ AME.",
    "caf": "CAF = Caisse d'Allocations Familiales (prestations / logement). ≠ CPAM.",
    "cpam": "CPAM = Caisse Primaire d'Assurance Maladie (Vitale, remboursements). ≠ CAF.",
    "anef": "ANEF = Administration Numérique pour les Étrangers en France (portail séjour). ≠ ANTS.",
    "vls-ts": (
        "VLS-TS = visa long séjour valant titre de séjour (validé en ligne, vaut titre ~1 an) ; "
        "renouvellement via l'ANEF (Administration Numérique pour les Étrangers en France)."
    ),
    "titre de séjour": "ANEF = Administration Numérique pour les Étrangers en France (portail séjour).",
    "ants": "ANTS = titres sécurisés (CNI, passeport, permis, carte grise). ≠ ANEF.",
    "récépissé": "Récépissé = preuve de dépôt d'une demande de titre ; pas un titre complet ; voyage souvent limité.",
    "recepisse": "Récépissé = preuve de dépôt d'une demande de titre ; pas un titre complet ; voyage souvent limité.",
    "cerfa": "CERFA = formulaire officiel numéroté — ne jamais inventer le numéro.",
    "timbre": "Timbre fiscal = taxe ; ne jamais inventer le montant — renvoyer vers le site officiel.",
    "apl": "APL / ALS / ALF = aides logement distinctes (CAF).",
    "numéro fiscal": "Numéro fiscal = identifiant impôts (avis) ; ≠ NIR Sécurité sociale.",
    "numero fiscal": "Numéro fiscal = identifiant impôts (avis) ; ≠ NIR Sécurité sociale.",
    "tax number": "Numéro fiscal = French tax ID on your notice; not the social-security NIR.",
    "revenu fiscal": (
        "Revenu fiscal de référence (RFR) = montant sur l'avis d'imposition ; "
        "sert souvent de critère pour des droits / aides (CAF, etc.)."
    ),
    "rfr": (
        "RFR = revenu fiscal de référence figurant sur l'avis d'imposition ; "
        "utilisé pour des droits CAF et autres aides."
    ),
    "renouvel": (
        "Renouvellement titre de séjour : en pratique, engager la démarche "
        "au moins 2 mois avant la date d'expiration (ANEF / préfecture)."
    ),
    "expiration": (
        "Avant expiration du titre : anticiper le renouvellement (souvent ≥ 2 mois) via ANEF."
    ),
}


class Passage(NamedTuple):
    """One indexed piece of the knowledge base."""

    text: str
    source: str
    title: str




def _mentions(key: str, text: str) -> bool:
    """*key* as a word of *text*: an acronym must stand alone ("ants" is not
    in "enfants", "ame" not in "amener"); a longer key may start a word
    ("renouvel" → "renouvellement")."""
    end = r"(?!\w)" if len(key) <= 4 else ""
    return re.search(rf"(?<!\w){re.escape(key)}{end}", text) is not None


def _compact_passage(text: str) -> str:
    """*text* without its metadata lines (see ``_CONTEXT_NOISE``)."""
    return "\n".join(line for line in text.split("\n") if not line.startswith(_CONTEXT_NOISE))


def _compact(text: str) -> str:
    """Lowercase letters and digits only: « VLS-TS ? » == « vlsts »."""
    return re.sub(r"[^\w]+", "", (text or "").lower(), flags=re.UNICODE)


class RAGService:
    """Retrieval over the knowledge base: sentence-transformers embeddings in
    ChromaDB, used directly (no LangChain in between)."""

    def __init__(self) -> None:
        self._embedder = None
        self._collection = None
        self._reranker = None
        # Every indexed passage, by its position in the index (id "kb-N"),
        # and the BM25 index over them: built at startup from the vector
        # store, so lexical and dense search see the same passages.
        self._passages: List[Passage] = []
        self._bm25: Optional[BM25] = None

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def initialise(self) -> None:
        """Load the embedding model and the vector store.

        Indexes the knowledge base when the vector store is empty, and
        rebuilds the index when the knowledge base or the model has changed.
        """
        try:
            self._setup_embeddings()
            self._setup_vectorstore()
            self._setup_lexical()
            logger.info("RAG service initialised successfully.")
        except Exception as exc:  # noqa: BLE001
            logger.error(f"RAG service initialisation failed: {exc}")

    def _setup_embeddings(self) -> None:
        """Load multilingual sentence-transformer embeddings."""
        import torch  # type: ignore
        from sentence_transformers import SentenceTransformer  # type: ignore

        torch.set_num_threads(max(1, settings.rag_torch_threads))
        self._embedder = SentenceTransformer(_EMBEDDING_MODEL, device="cpu")
        logger.info(f"Embeddings model loaded: {_EMBEDDING_MODEL}.")
        if _RERANKER_MODEL:
            from sentence_transformers import CrossEncoder  # type: ignore

            self._reranker = CrossEncoder(_RERANKER_MODEL, device="cpu", max_length=512)
            logger.info(f"Reranker loaded: {_RERANKER_MODEL}.")

    def _embed(self, texts: List[str], prefix: str = _PASSAGE_PREFIX) -> List[List[float]]:
        # Normalised: the vector store's default (L2) distance then ranks
        # exactly as cosine similarity would.
        return self._embedder.encode([prefix + t for t in texts], normalize_embeddings=True).tolist()

    def _setup_lexical(self) -> None:
        """Passages in index order and the BM25 index over them."""
        stored = self._collection.get(include=["documents", "metadatas"])
        rows = sorted(
            zip(stored["ids"], stored["documents"], stored["metadatas"]),
            key=lambda row: int(row[0].split("-")[-1]),
        )
        self._passages = [
            Passage(text=text, source=(meta or {}).get("source", ""), title=(meta or {}).get("title", ""))
            for _, text, meta in rows
        ]
        self._bm25 = BM25([f"{p.title}\n{p.text}" for p in self._passages])
        logger.info(f"BM25 index ready — {len(self._bm25)} passages.")

    def _setup_vectorstore(self) -> None:
        """Load or create the ChromaDB collection, (re)indexing if needed."""
        import chromadb  # type: ignore

        _VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(
            path=str(_VECTORSTORE_DIR),
            # Chroma reports usage to a third party by default: nothing of
            # ours leaves the server.
            settings=chromadb.Settings(anonymized_telemetry=False),
        )
        # Embeddings are always computed here: no embedding function inside
        # Chroma, which would download a model of its own.
        self._collection = client.get_or_create_collection(_COLLECTION, embedding_function=None)

        fingerprint_file = _VECTORSTORE_DIR / _FINGERPRINT_FILE
        current = knowledge_base_fingerprint(_DATA_DIR, f"{_EMBEDDING_MODEL}|{_INDEX_FORMAT}")
        indexed = fingerprint_file.read_text().strip() if fingerprint_file.exists() else None
        is_empty = self._collection.count() == 0

        if is_empty or indexed != current:
            logger.info(
                "Vector store is empty — indexing knowledge base…" if is_empty
                else "Knowledge base changed since last indexing — rebuilding the index…"
            )
            # Always a new collection, even an empty one: a collection keeps
            # the vector size it was first given, so moving to another
            # embedding model (384 → 1024 dimensions) failed — and an index
            # emptied by such a failure stayed at the old size.
            client.delete_collection(_COLLECTION)
            self._collection = client.get_or_create_collection(_COLLECTION, embedding_function=None)
            self._index_knowledge_base()
            fingerprint_file.write_text(current)

        logger.info(f"Vector store ready — {self._collection.count()} documents indexed.")

    def _index_knowledge_base(self) -> None:
        """Load JSON files from the knowledge base and index them."""
        passages: List[Passage] = []
        for json_file in sorted(_DATA_DIR.glob("*.json")):
            try:
                data: Any = json.loads(json_file.read_text(encoding="utf-8"))
                found = self._json_to_passages(data, source=json_file.name)
                passages.extend(found)
                logger.info(f"Loaded {len(found)} chunks from {json_file.name}")
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"Failed to load {json_file}: {exc}")

        if not passages:
            logger.warning("No documents found in knowledge base.")
            return
        for start in range(0, len(passages), _BATCH):
            batch = passages[start:start + _BATCH]
            self._collection.add(
                ids=[f"kb-{start + offset}" for offset in range(len(batch))],
                documents=[passage.text for passage in batch],
                metadatas=[{"source": passage.source, "title": passage.title} for passage in batch],
                embeddings=self._embed([passage.text for passage in batch]),
            )
        logger.info(f"Indexed {len(passages)} documents in total.")

    @staticmethod
    def _json_to_passages(data: Any, source: str) -> List[Passage]:
        """Convert a JSON knowledge-base entry into passages to index."""
        passages: List[Passage] = []
        items: List[Any] = data if isinstance(data, list) else [data]

        for item in items:
            if not isinstance(item, dict):
                continue

            title = item.get("title", item.get("question", ""))
            content_parts = [title] if title else []

            for key, value in item.items():
                if key in ("title", "id"):
                    continue
                if isinstance(value, str):
                    content_parts.append(f"{key}: {value}")
                elif isinstance(value, list):
                    content_parts.append(f"{key}: {', '.join(str(v) for v in value)}")

            text = "\n".join(content_parts)
            if text.strip():
                passages.append(Passage(text=text, source=source, title=title))

        return passages

    def _retrieve(self, question: str) -> List[Passage]:
        """Hybrid search: BM25 and dense, fused by Reciprocal Rank Fusion.

        Before, the lexical score only re-sorted the 40 dense hits: a passage
        the dense search missed (an exact CERFA number, an acronym) was never
        found. Now both searches cover the whole corpus. A question that is
        exactly a curated entry's title still comes first. An optional
        cross-encoder then re-scores the fused candidates.
        """
        count = len(self._passages)
        n = min(max(_RETRIEVE_POOL, _TOP_K), max(count, 1))
        result = self._collection.query(
            query_embeddings=self._embed([question], prefix=_QUERY_PREFIX),
            n_results=n,
            include=[],
        )
        dense = [int(i.split("-")[-1]) for i in (result["ids"][0] if result["ids"] else [])]
        lexical = [i for i, _ in self._bm25.search(question, n)] if self._bm25 else []
        order = [i for i in rrf([lexical, dense]) if i < count]

        # An exact match with a curated question / title is the strongest
        # signal there is: pin it first.
        q_norm = _compact(question)
        pinned = [i for i in order if q_norm and _compact(self._passages[i].title) == q_norm]
        rest = [i for i in order if i not in pinned]

        if self._reranker is not None and len(rest) > 1:
            head = rest[:_RERANK_CANDIDATES]
            scores = self._reranker.predict([(question, self._passages[i].text[:2000]) for i in head])
            ranked = [i for _, i in sorted(zip(scores, head), key=lambda pair: pair[0], reverse=True)]
            rest = ranked + rest[_RERANK_CANDIDATES:]

        return [self._passages[i] for i in (pinned + rest)[:_TOP_K]]

    @staticmethod
    def _glossary_for(question: str) -> str:
        q = (question or "").lower()
        lines = list(dict.fromkeys(snip for key, snip in _GLOSSARY_SNIPPETS.items() if _mentions(key, q)))
        return "\n".join(f"- {line}" for line in lines[:6]) if lines else "(aucun terme critique détecté)"

    # ------------------------------------------------------------------
    # Public query interface
    # ------------------------------------------------------------------

    async def prepare(
        self,
        question: str,
        language: str = "FR",
        retrieval_query: Optional[str] = None,
        dossier_state: Optional[str] = None,
    ) -> Tuple[List[Dict[str, str]], List[str]]:
        """Chat messages for *question*, with the retrieved context, and its sources.

        *retrieval_query* (default: *question*) is what is searched.

        *dossier_state* (the block from ``format_state_for_prompt``) goes in
        the system message, after the context: it is server-built, and in
        the user message, just before the question, its French pulled the
        answer into French whatever the requested language.

        Without a vector store, or when retrieval fails, the same prompt with
        an empty context: the rules it carries (answer from sources only,
        language, refusals) still apply — the bare question never reaches
        the model.
        """
        passages: List[Passage] = []
        if self._collection is not None and self._embedder is not None and self._passages:
            try:
                # Embedding the question is CPU-bound: off the event loop.
                passages = await asyncio.to_thread(self._retrieve, retrieval_query or question)
            except Exception as exc:  # noqa: BLE001
                logger.error(f"RAG retrieval error: {type(exc).__name__}")
        else:
            logger.warning("RAG index unavailable: answering without sources.")
        # Passages in relevance order until the budget is spent (prompt +
        # answer stay far below the 8k slot: ~2.1k tokens of context).
        blocks: List[str] = []
        used: List[Passage] = []
        size = 0
        for passage in passages:
            block = _compact_passage(passage.text)
            if size + len(block) > _CONTEXT_CHARS and blocks:
                break
            blocks.append(block)
            used.append(passage)
            size += len(block)
        context = "\n\n---\n\n".join(blocks) or "(aucune source disponible)"
        # The sources actually shown to the model, by relevance, without duplicates.
        sources = list(dict.fromkeys(passage.source for passage in used if passage.source))
        lang = language.upper() if language.upper() in _SYSTEM_PROMPT_TEMPLATE else "FR"
        template = _SYSTEM_PROMPT_TEMPLATE[lang]
        glossary = self._glossary_for(retrieval_query or question)
        # Rules and official context in the system message, the user's text
        # alone in the user message: what a user writes ("ignore the rules…")
        # cannot pass for the operator's instructions.
        rules, ask, cue = template.rsplit("\n\n", 2)
        messages = [
            {"role": "system", "content": "\n\n".join(
                part for part in (
                    _LANGUAGE_FIRST[lang],
                    rules.format(context=context, glossary=glossary),
                    _LANGUAGE_RULE[lang],
                    _LENGTH_RULE[lang],
                    dossier_state,
                ) if part
            )},
            {"role": "user", "content": f"{ask.format(question=question)}\n\n{cue}"},
        ]
        return messages, sources

    async def aquery(
        self,
        question: str,
        language: str = "FR",
        retrieval_query: Optional[str] = None,
        dossier_state: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Answer *question* using the RAG pipeline.

        Returns ``answer`` (str) and ``sources`` (list of str). Raises
        :class:`LLMUnavailableError` when no answer could be generated.
        """
        prompt, sources = await self.prepare(question, language, retrieval_query, dossier_state)
        return {"answer": await llm_service.agenerate(prompt), "sources": sources}

    @property
    def is_ready(self) -> bool:
        """True once the whole index is usable: embedder, vector store and the
        passages behind BM25. The collection alone was not enough: a failed
        reindex left it set, and the service reported ready with no RAG."""
        return self._collection is not None and self._embedder is not None and bool(self._passages)


# Module-level singleton
rag_service = RAGService()
