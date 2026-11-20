"""Add comparisons table for contract version comparison.

Revision ID: 0007_comparisons
Revises: 0006_auth_and_user_isolation
Create Date: 2026-11-20
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0007_comparisons"
down_revision: str | None = "0006_auth_and_user_isolation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "comparisons",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "doc_a_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "doc_b_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("status", sa.String(32), nullable=False, server_default="completed"),
        sa.Column("result", postgresql.JSONB, nullable=True),
        sa.Column("summary", postgresql.JSONB, nullable=True),
        sa.Column("algorithm_version", sa.String(32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_comparisons_user_created",
        "comparisons",
        ["user_id", "created_at"],
    )
    op.create_index(
        "ix_comparisons_docs",
        "comparisons",
        ["doc_a_id", "doc_b_id", "algorithm_version"],
    )


def downgrade() -> None:
    op.drop_index("ix_comparisons_docs", table_name="comparisons")
    op.drop_index("ix_comparisons_user_created", table_name="comparisons")
    op.drop_table("comparisons")
