"""Beta product feedback from signed-in users.

Revision ID: 0010_beta_feedback
Revises: 0009_invite_codes
Create Date: 2026-12-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision: str = "0010_beta_feedback"
down_revision: str | None = "0009_invite_codes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "beta_feedback",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message", sa.Text, nullable=False),
        sa.Column("page", sa.String(200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("length(message) BETWEEN 1 AND 2000", name="ck_beta_feedback_message_length"),
    )
    op.create_index("ix_beta_feedback_user_id", "beta_feedback", ["user_id"])
    op.create_index("ix_beta_feedback_created_at", "beta_feedback", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_beta_feedback_created_at", table_name="beta_feedback")
    op.drop_index("ix_beta_feedback_user_id", table_name="beta_feedback")
    op.drop_table("beta_feedback")
