"""Conversation persistence — PostgreSQL, schema ``ai``.

The schema is owned by Alembic migrations (``ai-service/alembic``), applied at
startup by :func:`run_migrations`. These models describe it; they never create
or alter tables themselves.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import (
    Boolean, Column, Date, DateTime, ForeignKey, MetaData, SmallInteger, String, Text, delete, func, select,
)
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship

from app.core.config import settings

SCHEMA = "ai"

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------


class Base(DeclarativeBase):
    """Shared declarative base, bound to the ``ai`` schema."""

    metadata = MetaData(schema=SCHEMA)


class Conversation(Base):
    """Represents a chat conversation session."""

    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True)
    # Account that owns the conversation, NULL for anonymous chats (accueil).
    # Only set from a verified frontend token — see app.core.security.
    user_id = Column(String(36), nullable=True, index=True)
    language = Column(String(5), server_default="FR")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    messages = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan", passive_deletes=True
    )


class Message(Base):
    """A single message within a conversation."""

    __tablename__ = "messages"

    id = Column(String(36), primary_key=True)
    conversation_id = Column(
        String(36), ForeignKey(Conversation.id, ondelete="CASCADE"), nullable=False, index=True
    )
    role = Column(String(20), nullable=False)  # 'user' | 'assistant'
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # The user's rating of an assistant answer: 1, -1, or NULL (not rated).
    feedback = Column(SmallInteger, nullable=True)
    feedback_at = Column(DateTime(timezone=True), nullable=True)

    conversation = relationship("Conversation", back_populates="messages")


class DocumentCheck(Base):
    """Latest pre-check of a filed document, as shown to its owner."""

    __tablename__ = "document_checks"

    document_id = Column(String(36), primary_key=True)
    user_id = Column(String(36), nullable=False, index=True)
    document_type = Column(String(200), nullable=False)
    category = Column(String(20), nullable=False)
    status = Column(String(10), nullable=False)
    text_read = Column(Boolean, nullable=False)
    checks = Column(JSONB, nullable=False)
    suggested_slot = Column(String(200), nullable=True)
    analysed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_on = Column(Date, nullable=True)
    dated_on = Column(Date, nullable=True)


class AlertSent(Base):
    """A reminder already handed out for e-mail: one per document, kind and step."""

    __tablename__ = "alerts_sent"

    document_id = Column(String(36), primary_key=True)
    kind = Column(String(30), primary_key=True)
    step = Column(SmallInteger, primary_key=True)
    user_id = Column(String(36), nullable=False, index=True)
    sent_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


# ---------------------------------------------------------------------------
# Migrations
# ---------------------------------------------------------------------------

_ALEMBIC_DIR = Path(__file__).resolve().parents[2] / "alembic"


def _upgrade_to_head() -> None:
    from alembic import command
    from alembic.config import Config

    config = Config()
    config.set_main_option("script_location", str(_ALEMBIC_DIR))
    config.set_main_option("sqlalchemy.url", settings.database_url)
    command.upgrade(config, "head")


async def run_migrations() -> None:
    """Bring the schema up to date (idempotent).

    Run in a thread: Alembic's async environment starts its own event loop,
    which cannot nest inside the application's.
    """
    await asyncio.to_thread(_upgrade_to_head)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def get_session() -> AsyncSession:  # type: ignore[return]
    """Yield an async SQLAlchemy session."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session


async def _delete_conversations(session: AsyncSession, condition) -> int:
    """Delete the conversations matching ``condition``; messages cascade."""
    result = await session.execute(delete(Conversation).where(condition))
    await session.commit()
    return result.rowcount or 0


async def delete_user_conversations(user_id: str) -> int:
    """Erase every conversation owned by ``user_id``. Returns how many."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return await _delete_conversations(session, Conversation.user_id == user_id)


async def save_document_check(**row) -> None:
    """Store a document's latest pre-check (replacing the previous one)."""
    statement = insert(DocumentCheck).values(**row)
    statement = statement.on_conflict_do_update(
        index_elements=[DocumentCheck.document_id],
        set_={**{k: statement.excluded[k] for k in row if k != "document_id"}, "analysed_at": func.now()},
    )
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await session.execute(statement)
        await session.commit()


async def load_document_checks(user_id: str, document_ids: list[str]) -> list[DocumentCheck]:
    """The caller's own stored pre-checks among ``document_ids``."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        result = await session.execute(
            select(DocumentCheck).where(
                DocumentCheck.user_id == user_id, DocumentCheck.document_id.in_(document_ids)
            )
        )
        return list(result.scalars())


async def delete_user_document_checks(user_id: str) -> int:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await session.execute(delete(AlertSent).where(AlertSent.user_id == user_id))
        result = await session.execute(delete(DocumentCheck).where(DocumentCheck.user_id == user_id))
        await session.commit()
        return result.rowcount or 0


async def delete_document_check(user_id: str, document_id: str) -> int:
    """Forget a removed document: no alert may outlive it."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await session.execute(delete(AlertSent).where(
            AlertSent.user_id == user_id, AlertSent.document_id == document_id))
        result = await session.execute(delete(DocumentCheck).where(
            DocumentCheck.user_id == user_id, DocumentCheck.document_id == document_id))
        await session.commit()
        return result.rowcount or 0


async def latest_checks_with_dates(user_id: Optional[str] = None) -> list[DocumentCheck]:
    """Each user's latest pre-check per document label, when it holds a date.

    Latest per label: a piece filed again under the same label replaces the
    old one, whose row may linger until the purge.
    """
    statement = (
        select(DocumentCheck)
        .where((DocumentCheck.expires_on.is_not(None)) | (DocumentCheck.dated_on.is_not(None)))
        .order_by(DocumentCheck.user_id, DocumentCheck.document_type, DocumentCheck.analysed_at.desc())
        .distinct(DocumentCheck.user_id, DocumentCheck.document_type)
    )
    if user_id is not None:
        statement = statement.where(DocumentCheck.user_id == user_id)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return list((await session.execute(statement)).scalars())


async def claim_alert(user_id: str, document_id: str, kind: str, step: int) -> bool:
    """Record a reminder as handed out; False if it already was (any instance)."""
    statement = insert(AlertSent).values(
        user_id=user_id, document_id=document_id, kind=kind, step=step
    ).on_conflict_do_nothing()
    async with AsyncSession(engine, expire_on_commit=False) as session:
        result = await session.execute(statement)
        await session.commit()
        return bool(result.rowcount)


async def purge_expired_document_checks(retention_days: int) -> int:
    """Pre-checks older than the documents themselves may be kept."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await session.execute(delete(AlertSent).where(AlertSent.sent_at < cutoff))
        result = await session.execute(delete(DocumentCheck).where(DocumentCheck.analysed_at < cutoff))
        await session.commit()
        return result.rowcount or 0


async def purge_expired_conversations(retention_days: int) -> int:
    """Erase conversations inactive for more than ``retention_days``."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention_days)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return await _delete_conversations(session, Conversation.updated_at < cutoff)

