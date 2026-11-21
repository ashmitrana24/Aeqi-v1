"""Include parser_version in comparisons cache key and migration index.

Revision ID: 0008_comparison_parser_versions
Revises: 0007_comparisons
Create Date: 2026-11-21
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0008_comparison_parser_versions"
down_revision: str | None = "0007_comparisons"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Add parser_version to documents
    op.add_column(
        "documents",
        sa.Column("parser_version", sa.String(32), server_default="1.0.0", nullable=False),
    )

    # 2. Add parser_version_a and parser_version_b to comparisons
    op.add_column(
        "comparisons",
        sa.Column("parser_version_a", sa.String(32), server_default="1.0.0", nullable=False),
    )
    op.add_column(
        "comparisons",
        sa.Column("parser_version_b", sa.String(32), server_default="1.0.0", nullable=False),
    )

    # 3. Drop old ix_comparisons_docs and create updated multi-column cache index
    op.drop_index("ix_comparisons_docs", table_name="comparisons")
    op.create_index(
        "ix_comparisons_docs",
        "comparisons",
        ["doc_a_id", "doc_b_id", "parser_version_a", "parser_version_b", "algorithm_version"],
    )


def downgrade() -> None:
    op.drop_index("ix_comparisons_docs", table_name="comparisons")
    op.create_index(
        "ix_comparisons_docs",
        "comparisons",
        ["doc_a_id", "doc_b_id", "algorithm_version"],
    )
    op.drop_column("comparisons", "parser_version_b")
    op.drop_column("comparisons", "parser_version_a")
    op.drop_column("documents", "parser_version")
