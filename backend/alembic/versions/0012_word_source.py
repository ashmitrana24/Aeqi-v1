"""Remember the original Word file of a document that was converted to PDF.

Revision ID: 0012_word_source
Revises: 0011_clause_risk
Create Date: 2026-12-25
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0012_word_source"
down_revision: str | None = "0011_clause_risk"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("source_key", sa.String(256), nullable=True))


def downgrade() -> None:
    op.drop_column("documents", "source_key")
