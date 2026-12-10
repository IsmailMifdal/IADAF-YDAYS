"""Chat service — manages conversation sessions and delegates to RAG."""

import re
import uuid
from typing import AsyncIterator, Dict, List, Optional, Tuple

from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import database
from app.models.database import Conversation, Message
from app.services.llm_service import llm_service
from app.services.rag_service import rag_service
from app.skills.faq_overlay import faq_overlay
from app.skills.service import run_skill


_EN_WORDS = frozenset(
    "the is are my what how can do does i you your to for with and of "
    "please where when which need have".split()
)
_FR_WORDS = frozenset(
    "le la les un une des de du mon ma mes est sont je vous pour avec et "
    "comment quel quelle quand ou dois faut".split()
)
_ES_WORDS = frozenset(
    "el los las es son mi mis su usted para con y como cual cuando donde "
    "necesito puedo tengo qué cómo cuál dónde porque pero".split()
)
_ARABIC = re.compile(r"[\u0600-\u06FF]")


def _detect_language(message: str, fallback: str = "FR") -> str:
    """Answer in the user's language when a French-interface user writes in
    English, Spanish or Arabic.

    Only the default (FR) is ever overridden: a language the user chose
    explicitly (EN, ES, AR) is kept. Whole words are counted — substrings
    such as "is" in "permiso" or "a" in French without accents never count.
    """
    fallback = (fallback or "FR").upper()
    if fallback != "FR":
        return fallback
    text = message or ""
    # Mostly Arabic script: an Arabic question in the French interface.
    letters = re.findall(r"[^\W\d_]", text)
    if letters and len(_ARABIC.findall(text)) > len(letters) / 2:
        return "AR"
    words = re.findall(r"[a-záéíóúñü']+", text.lower())
    en = sum(1 for w in words if w in _EN_WORDS)
    es = sum(1 for w in words if w in _ES_WORDS)
    fr = sum(1 for w in words if w in _FR_WORDS)
    if en >= 2 and en > fr and en > es:
        return "EN"
    # « ñ », « ¿ » and « ¡ » are Spanish only; otherwise the same word count.
    if (es >= 2 and es > fr and es > en) or re.search(r"[ñ¿¡]", text):
        return "ES"
    return fallback

STREAM_ERROR_MESSAGE = (
    "La réponse a été interrompue par une erreur. Veuillez réessayer ; "
    "si le problème persiste, consultez service-public.fr."
)

FAQ_SOURCE = "quality_v3_patches.json"


def _faq_answer(message: str, lang: str, skill_result: Dict[str, object]) -> Optional[str]:
    """Curated answer for a known question, or None.

    Product facts: any language, any dossier. The other patches: French
    only (they are written in French), and never when the question comes
    with a dossier state: a canned answer would ignore it.
    """
    # Facts about IADAF itself (retention, formats…) hold in any dossier and
    # have their own entry per language: always served. In a pack the user
    # always has a dossier state, so without this they were never served.
    product = faq_overlay.match(message, tag="product")
    if product:
        return product
    if lang != "FR" or skill_result.get("prompt_state"):
        return None
    return faq_overlay.match(message)


class ChatService:
    """Handles multi-turn conversations using RAG for answer generation."""

    async def chat(
        self,
        session: AsyncSession,
        message: str,
        conversation_id: Optional[str],
        language: str = "FR",
        user_id: Optional[str] = None,
        *,
        chemin_id: Optional[str] = None,
        pack_slug: Optional[str] = None,
        provided_documents: Optional[List[str]] = None,
        piece_statuses: Optional[Dict[str, str]] = None,
        skill: Optional[str] = None,
    ) -> Dict[str, object]:
        """Process a user message and return the assistant response.

        Args:
            session: Async SQLAlchemy session.
            message: The user's message.
            conversation_id: Existing conversation ID or ``None`` for a new one.
            language: Desired response language.
            user_id: Verified account id, or ``None`` for an anonymous chat.

        Returns:
            dict with ``response`` (str), ``conversation_id`` (str),
            and ``sources`` (list[str]).
        """
        lang = _detect_language(message, language or "FR")
        conversation = await self._start_turn(session, message, conversation_id, lang, user_id)

        skill_result = run_skill(
            message,
            skill=skill,  # type: ignore[arg-type]
            chemin_id=chemin_id,
            pack_slug=pack_slug,
            provided_documents=provided_documents,
            piece_statuses=piece_statuses,
            language=lang,
        )
        sources: List[str] = []
        if skill_result.get("needs_llm"):
            faq = _faq_answer(message, lang, skill_result)
            if faq:
                answer, sources = faq, [FAQ_SOURCE]
            else:
                result = await rag_service.aquery(
                    question=message,
                    language=lang,
                    dossier_state=skill_result.get("prompt_state"),
                )
                answer = result["answer"]
                sources = result.get("sources", [])
        else:
            answer = skill_result.get("response") or ""

        message_id = self._add_answer(session, conversation, answer)
        await session.commit()

        logger.debug(
            f"Chat — conversation={conversation.id} skill={skill_result.get('skill')} sources={sources}"
        )

        return {
            "response": answer,
            "conversation_id": conversation.id,
            "sources": sources,
            "skill": skill_result.get("skill"),
            "dossier_state": skill_result.get("dossier_state"),
            "message_id": message_id,
        }

    async def chat_stream(
        self,
        message: str,
        conversation_id: Optional[str],
        language: str = "FR",
        user_id: Optional[str] = None,
        *,
        chemin_id: Optional[str] = None,
        pack_slug: Optional[str] = None,
        provided_documents: Optional[List[str]] = None,
        piece_statuses: Optional[Dict[str, str]] = None,
        skill: Optional[str] = None,
    ) -> AsyncIterator[Tuple[str, Dict[str, object]]]:
        """Same as :meth:`chat`, the answer streamed as it is generated.

        Yields ``(event, data)`` pairs: ``meta`` (conversation id) first, then
        one ``token`` per piece of text, then ``done`` (sources) — or
        ``error`` if the answer broke off. The answer is stored once complete;
        an interrupted one is not.

        Opens its own session: the stream outlives the request handler, and
        with it any session the handler's dependencies provided.
        """
        lang = _detect_language(message, language or "FR")
        async with AsyncSession(database.engine, expire_on_commit=False) as session:
            conversation = await self._start_turn(
                session, message, conversation_id, lang, user_id
            )
            # The question is kept even if the answer fails, as in chat().
            await session.commit()
            yield "meta", {"conversation_id": conversation.id}

            skill_result = run_skill(
                message,
                skill=skill,  # type: ignore[arg-type]
                chemin_id=chemin_id,
                pack_slug=pack_slug,
                provided_documents=provided_documents,
                piece_statuses=piece_statuses,
                language=lang,
            )
            if not skill_result.get("needs_llm"):
                answer = skill_result.get("response") or ""
                message_id = self._add_answer(session, conversation, answer)
                await session.commit()
                yield "token", {"text": answer}
                yield "done", {
                    "message_id": message_id,
                    "sources": [],
                    "skill": skill_result.get("skill"),
                    "dossier_state": skill_result.get("dossier_state"),
                }
                return

            faq = _faq_answer(message, lang, skill_result)
            if faq:
                # Same answer as chat(): the two routes must not disagree.
                message_id = self._add_answer(session, conversation, faq)
                await session.commit()
                yield "token", {"text": faq}
                yield "done", {
                    "message_id": message_id,
                    "sources": [FAQ_SOURCE],
                    "skill": skill_result.get("skill"),
                    "dossier_state": skill_result.get("dossier_state"),
                }
                return

            pieces: List[str] = []
            try:
                prompt, sources = await rag_service.prepare(
                    message, lang, dossier_state=skill_result.get("prompt_state")
                )
                async for piece in llm_service.astream(prompt):
                    pieces.append(piece)
                    yield "token", {"text": piece}
            except Exception as exc:  # noqa: BLE001
                logger.error(f"Chat stream error — conversation={conversation.id}: {type(exc).__name__}")
                yield "error", {"message": STREAM_ERROR_MESSAGE}
                return

            message_id = self._add_answer(session, conversation, "".join(pieces))
            await session.commit()
            logger.debug(f"Chat stream — conversation={conversation.id} sources={sources}")
            yield "done", {
                "message_id": message_id,
                "sources": sources,
                "skill": skill_result.get("skill"),
                "dossier_state": skill_result.get("dossier_state"),
            }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _start_turn(
        self,
        session: AsyncSession,
        message: str,
        conversation_id: Optional[str],
        language: str,
        user_id: Optional[str],
    ) -> Conversation:
        """The caller's conversation, with the user's message added."""
        conversation = await self._get_or_create_conversation(
            session, conversation_id, language, user_id
        )
        # Adding messages doesn't touch the conversation row, so bump it by
        # hand: the retention purge measures inactivity from this timestamp.
        conversation.updated_at = func.now()
        session.add(
            Message(
                id=str(uuid.uuid4()),
                conversation_id=conversation.id,
                role="user",
                content=message,
            )
        )
        return conversation

    @staticmethod
    def _add_answer(session: AsyncSession, conversation: Conversation, answer: str) -> str:
        """Store *answer*; return its id (what the user rates it by)."""
        conversation.updated_at = func.now()
        message_id = str(uuid.uuid4())
        session.add(
            Message(
                id=message_id,
                conversation_id=conversation.id,
                role="assistant",
                content=answer,
            )
        )
        return message_id

    async def rate_answer(
        self, session: AsyncSession, message_id: str, rating: int, user_id: Optional[str]
    ) -> bool:
        """Record *rating* (1, -1; 0 withdraws it) on the caller's answer.

        Only the conversation's owner may rate it, as only they may resume it;
        ``False`` when there is no such answer for this caller.
        """
        result = await session.execute(
            select(Message)
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(Message.id == message_id, Message.role == "assistant")
            .where(
                Conversation.user_id == user_id
                if user_id is not None
                else Conversation.user_id.is_(None)
            )
        )
        message = result.scalar_one_or_none()
        if message is None:
            return False
        message.feedback = rating or None
        message.feedback_at = func.now() if rating else None
        await session.commit()
        # Counted, never the text: the content stays in the conversation.
        logger.info(f"Answer feedback — rating={rating}")
        return True

    @staticmethod
    async def _get_or_create_conversation(
        session: AsyncSession,
        conversation_id: Optional[str],
        language: str,
        user_id: Optional[str],
    ) -> Conversation:
        """Return the caller's existing conversation or create a new one.

        A conversation is only resumed by its owner (or, for an anonymous one,
        by another anonymous caller): knowing an id is not enough to read into
        or append to someone else's history.
        """
        if conversation_id:
            result = await session.execute(
                select(Conversation).where(Conversation.id == conversation_id)
            )
            conversation = result.scalar_one_or_none()
            if conversation and conversation.user_id == user_id:
                return conversation

        # Create a new conversation
        conversation = Conversation(
            id=str(uuid.uuid4()),
            language=language,
            user_id=user_id,
        )
        session.add(conversation)
        await session.flush()
        return conversation


# Module-level singleton
chat_service = ChatService()
