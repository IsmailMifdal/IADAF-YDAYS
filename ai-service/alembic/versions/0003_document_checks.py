"""Pre-check results of filed documents, so they survive a page reload.

Only what the user is shown: statuses and fixed messages (a date may appear
in one, e.g. « expiré depuis le … »). Never the text read in the document.
Kept as long as the documents themselves (180 days), erased with the account.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SCHEMA = "ai"


def upgrade() -> None:
    op.create_table(
        "document_checks",
        sa.Column("document_id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("document_type", sa.String(200), nullable=False),
        sa.Column("category", sa.String(20), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("text_read", sa.Boolean, nullable=False),
        sa.Column("checks", postgresql.JSONB, nullable=False),
        # The pack slot the content looks like, for a file filed loose.
        sa.Column("suggested_slot", sa.String(200), nullable=True),
        sa.Column("analysed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema=SCHEMA,
    )
    op.create_index("ix_document_checks_user_id", "document_checks", ["user_id"], schema=SCHEMA)
    op.create_index("ix_document_checks_analysed_at", "document_checks", ["analysed_at"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_table("document_checks", schema=SCHEMA)
