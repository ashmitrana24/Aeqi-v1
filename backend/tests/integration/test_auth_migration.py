"""Integration tests for 0006_auth_and_user_isolation migration and legacy claim CLI."""

from __future__ import annotations

import subprocess
import sys
import uuid
from datetime import UTC, datetime

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select, text

from clauseguard.auth.claim_legacy import LEGACY_EMAIL, LEGACY_USER_ID, claim_legacy_documents
from clauseguard.db.models import Document, User
from clauseguard.db.session import _get_engine, get_session


from pathlib import Path

@pytest.mark.integration
def test_migration_and_legacy_claim_on_populated_db() -> None:
    engine = _get_engine()
    backend_dir = Path(__file__).resolve().parent.parent.parent
    alembic_ini_path = backend_dir / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini_path))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))

    # Step 1: Ensure we are at 0005_conversations
    command.downgrade(alembic_cfg, "0005_conversations")

    # Verify pre-migration state: user_id column does NOT exist in documents
    insp = inspect(engine)
    doc_cols = [c["name"] for c in insp.get_columns("documents")]
    assert "user_id" not in doc_cols
    assert "users" not in insp.get_table_names()

    # Step 2: Populate documents table before migration (legacy state)
    doc_id_1 = uuid.uuid4()
    doc_id_2 = uuid.uuid4()
    now_dt = datetime.now(UTC)

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO documents (id, sha256, original_filename, size_bytes, storage_key, needs_ocr, created_at)
                VALUES 
                    (:id1, 'hash_pre_migration_1', 'contract1.pdf', 1024, 'key1', false, :now),
                    (:id2, 'hash_pre_migration_2', 'contract2.pdf', 2048, 'key2', false, :now)
                """
            ),
            {"id1": doc_id_1, "id2": doc_id_2, "now": now_dt},
        )

    # Step 3: Run upgrade to head (0006_auth_and_user_isolation)
    command.upgrade(alembic_cfg, "head")

    # Verify post-migration schema
    insp = inspect(engine)
    doc_cols = [c["name"] for c in insp.get_columns("documents")]
    assert "user_id" in doc_cols
    tables = insp.get_table_names()
    assert "users" in tables
    assert "sessions" in tables
    assert "email_tokens" in tables

    # Step 4: Verify legacy user was created and documents backfilled
    with get_session() as session:
        legacy_user = session.execute(
            select(User).where(User.email == LEGACY_EMAIL)
        ).scalar_one_or_none()
        assert legacy_user is not None
        assert legacy_user.id == LEGACY_USER_ID

        docs = session.execute(
            select(Document).where(Document.id.in_([doc_id_1, doc_id_2]))
        ).scalars().all()
        assert len(docs) == 2
        for doc in docs:
            assert doc.user_id == legacy_user.id

        # Step 5: Create a real user and claim legacy documents
        real_user_id = uuid.uuid4()
        real_email = "lawyer@example.com"
        real_user = User(
            id=real_user_id,
            email=real_email,
            password_hash="argon2id$testhash",
            full_name="Jane Lawyer",
            email_verified_at=datetime.now(UTC),
        )
        session.add(real_user)
        session.commit()

    # Step 6: Test claim_legacy_documents
    claimed_count = claim_legacy_documents(real_email)
    assert claimed_count == 2

    with get_session() as session:
        reassigned_docs = session.execute(
            select(Document).where(Document.id.in_([doc_id_1, doc_id_2]))
        ).scalars().all()
        for doc in reassigned_docs:
            assert doc.user_id == real_user_id

    # Step 7: Test CLI via subprocess
    # First create another document under legacy user to test CLI
    doc_id_3 = uuid.uuid4()
    with get_session() as session:
        doc3 = Document(
            id=doc_id_3,
            user_id=LEGACY_USER_ID,
            sha256="hash_pre_migration_3",
            original_filename="contract3.pdf",
            size_bytes=3072,
            storage_key="key3",
        )
        session.add(doc3)
        session.commit()

    cmd = [
        sys.executable,
        "-m",
        "clauseguard.auth.claim_legacy",
        "--email",
        real_email,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert "Successfully claimed 1 legacy document(s)" in res.stdout

    with get_session() as session:
        doc3_db = session.get(Document, doc_id_3)
        assert doc3_db is not None
        assert doc3_db.user_id == real_user_id

    # Step 8: Test downgrade on database with data
    command.downgrade(alembic_cfg, "0005_conversations")
    insp = inspect(engine)
    assert "user_id" not in [c["name"] for c in insp.get_columns("documents")]
    assert "users" not in insp.get_table_names()

    # Clean up by re-upgrading to head
    command.upgrade(alembic_cfg, "head")
