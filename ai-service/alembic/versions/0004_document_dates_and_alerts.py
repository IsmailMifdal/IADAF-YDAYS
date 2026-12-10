"""Dates read in documents, and the reminders already handed out.

``expires_on`` (identity documents) and ``dated_on`` (proofs of address) feed
the reminders: renewal of a residence permit, a proof grown too old. A
reminder is handed out once per document, kind and step (``alerts_sent``),
whatever the number of service instances.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

SCHEMA = "ai"


def upgrade() -> None:
    op.add_column("document_checks", sa.Column("expires_on", sa.Date, nullable=True), schema=SCHEMA)
    op.add_column("document_checks", sa.Column("dated_on", sa.Date, nullable=True), schema=SCHEMA)
    op.create_table(
        "alerts_sent",
        sa.Column("document_id", sa.String(36), primary_key=True),
        sa.Column("kind", sa.String(30), primary_key=True),
        sa.Column("step", sa.SmallInteger, primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema=SCHEMA,
    )
    op.create_index("ix_alerts_sent_user_id", "alerts_sent", ["user_id"], schema=SCHEMA)


def downgrade() -> None:
    op.drop_table("alerts_sent", schema=SCHEMA)
    op.drop_column("document_checks", "dated_on", schema=SCHEMA)
    op.drop_column("document_checks", "expires_on", schema=SCHEMA)
