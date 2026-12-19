"""Beta invite codes; users remember which code they signed up with.

Revision ID: 0009_invite_codes
Revises: 0008_comparison_parser_versions
Create Date: 2026-12-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from alembic import op

revision: str = "0009_invite_codes"
down_revision: str | None = "0008_comparison_parser_versions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "invite_codes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(64), nullable=False, unique=True),
        sa.Column("max_uses", sa.Integer, nullable=False),
        sa.Column("used_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("max_uses >= 1", name="ck_invite_codes_max_uses"),
        sa.CheckConstraint("used_count >= 0 AND used_count <= max_uses", name="ck_invite_codes_used_count"),
    )
    op.create_index("ix_invite_codes_created_by", "invite_codes", ["created_by"])
    op.add_column(
        "users",
        sa.Column("invite_code_id", UUID(as_uuid=True), sa.ForeignKey("invite_codes.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_users_invite_code_id", "users", ["invite_code_id"])


def downgrade() -> None:
    op.drop_index("ix_users_invite_code_id", table_name="users")
    op.drop_column("users", "invite_code_id")
    op.drop_index("ix_invite_codes_created_by", table_name="invite_codes")
    op.drop_table("invite_codes")
