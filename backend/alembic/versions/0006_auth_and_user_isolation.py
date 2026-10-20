"""Auth and user isolation schema with legacy owner backfill.

Revision ID: 0006_auth_and_user_isolation
Revises: 0005_conversations
Create Date: 2026-10-20
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0006_auth_and_user_isolation"
down_revision: str | None = "0005_conversations"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LEGACY_USER_ID = uuid.UUID("80e3c544-7935-5147-925a-df3eb2f56b3b")
LEGACY_EMAIL = "legacy@local.invalid"


def upgrade() -> None:
    # 1. Create table: users
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=True),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failed_logins", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # 2. Create table: sessions
    op.create_table(
        "sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "last_seen_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("user_agent", sa.String(512), nullable=True),
        sa.Column("ip", sa.String(64), nullable=True),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_token_hash", "sessions", ["token_hash"])

    # 3. Create table: email_tokens
    op.create_table(
        "email_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("purpose", sa.String(32), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_email_tokens_user_id", "email_tokens", ["user_id"])
    op.create_index("ix_email_tokens_token_hash", "email_tokens", ["token_hash"])
    op.create_index(
        "ix_email_tokens_user_purpose", "email_tokens", ["user_id", "purpose"]
    )

    # 4. Insert legacy owner user
    conn = op.get_bind()
    conn.execute(
        sa.text(
            """
            INSERT INTO users (id, email, password_hash, full_name, email_verified_at, failed_logins, created_at)
            VALUES (:id, :email, :password_hash, :full_name, now(), 0, now())
            ON CONFLICT (email) DO NOTHING
            """
        ),
        {
            "id": LEGACY_USER_ID,
            "email": LEGACY_EMAIL,
            "password_hash": "!unusable$legacy$clauseguard$password$",
            "full_name": "Legacy Owner",
        },
    )

    # 5. Add user_id column to documents (initially nullable)
    op.add_column(
        "documents",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
    )

    # 6. Backfill existing documents to legacy user
    conn.execute(
        sa.text(
            """
            UPDATE documents
            SET user_id = :legacy_id
            WHERE user_id IS NULL
            """
        ),
        {"legacy_id": LEGACY_USER_ID},
    )

    # 7. Make documents.user_id NOT NULL and add foreign key & index
    op.alter_column("documents", "user_id", nullable=False)
    op.create_foreign_key(
        "fk_documents_user_id_users",
        "documents",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_documents_user_id", "documents", ["user_id"])

    # 8. Adjust sha256 index from global unique to per-user unique
    op.drop_index("ix_documents_sha256", table_name="documents")
    op.create_index("ix_documents_sha256", "documents", ["sha256"], unique=False)
    op.create_unique_constraint(
        "uq_documents_user_sha256", "documents", ["user_id", "sha256"]
    )


def downgrade() -> None:
    # 1. Revert sha256 uniqueness
    op.drop_constraint("uq_documents_user_sha256", "documents", type_="unique")
    op.drop_index("ix_documents_sha256", table_name="documents")
    op.create_index("ix_documents_sha256", "documents", ["sha256"], unique=True)

    # 2. Revert documents.user_id
    op.drop_index("ix_documents_user_id", table_name="documents")
    op.drop_constraint("fk_documents_user_id_users", "documents", type_="foreignkey")
    op.drop_column("documents", "user_id")

    # 3. Drop tables
    op.drop_table("email_tokens")
    op.drop_table("sessions")
    op.drop_table("users")
