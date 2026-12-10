"""Answer feedback: the 👍 / 👎 a user gives an assistant message.

Kept on the message itself, so it goes with the conversation: the same
30-day retention and the same erasure on account deletion.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHEMA = "ai"


def upgrade() -> None:
    # 1 = useful, -1 = not useful, NULL = not rated (or rating withdrawn).
    op.add_column("messages", sa.Column("feedback", sa.SmallInteger, nullable=True), schema=SCHEMA)
    op.add_column(
        "messages", sa.Column("feedback_at", sa.DateTime(timezone=True), nullable=True), schema=SCHEMA
    )


def downgrade() -> None:
    op.drop_column("messages", "feedback_at", schema=SCHEMA)
    op.drop_column("messages", "feedback", schema=SCHEMA)
