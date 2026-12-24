"""Clause risk summary per document, separate from the integrity summary.

Revision ID: 0011_clause_risk
Revises: 0010_beta_feedback
Create Date: 2026-12-24
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

from alembic import op

revision: str = "0011_clause_risk"
down_revision: str | None = "0010_beta_feedback"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "clause_risk_summaries",
        sa.Column("document_id", UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("score", sa.Integer, nullable=True),
        sa.Column("band", sa.String(16), nullable=True),
        sa.Column("summary", JSONB, nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("clause_risk_summaries")
