"""Upload edge cases: re-upload after reprocess, concurrent duplicate, parser error text."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from clauseguard.config import Settings
from clauseguard.db.models import Document, Job
from clauseguard.db.session import get_session
from clauseguard.storage.file_store import FileStore
from tests.integration.test_upload_pipeline import _make_pdf


@pytest.mark.integration
def test_reupload_after_reprocess_returns_latest_job(client: TestClient, test_cfg: Settings) -> None:
    pdf = _make_pdf("1. Alpha\nBody\n\n2. Beta\nBody")
    first = client.post("/v1/documents", files={"file": ("a.pdf", pdf, "application/pdf")}).json()

    # A reprocess adds a second job for the same document.
    second_job_id = uuid.uuid4()
    with get_session() as s:
        s.add(Job(
            id=second_job_id,
            document_id=uuid.UUID(first["document_id"]),
            status="queued",
            attempts=0,
            max_attempts=test_cfg.max_attempts,
            created_at=datetime.now(UTC) + timedelta(seconds=5),
        ))
        s.commit()

    r = client.post("/v1/documents", files={"file": ("a.pdf", pdf, "application/pdf")})
    assert r.status_code == 200
    assert r.json()["deduplicated"] is True
    assert r.json()["job_id"] == str(second_job_id)


@pytest.mark.integration
def test_concurrent_duplicate_upload_returns_existing(
    client: TestClient, test_user: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf = _make_pdf("1. Gamma\nBody\n\n2. Delta\nBody")
    sha = hashlib.sha256(pdf).hexdigest()
    rival_id = uuid.uuid4()
    original_save = FileStore.save

    def save_then_lose_race(self: FileStore, data: bytes, digest: str) -> str:
        key = original_save(self, data, digest)
        # A parallel request for the same user and file commits first.
        with get_session() as s:
            s.add(Document(
                id=rival_id, user_id=test_user.id, sha256=digest, original_filename="rival.pdf",
                size_bytes=len(data), storage_key=key, page_count=None, needs_ocr=False,
                created_at=datetime.now(UTC),
            ))
            s.commit()
        return key

    monkeypatch.setattr(FileStore, "save", save_then_lose_race)
    r = client.post("/v1/documents", files={"file": ("b.pdf", pdf, "application/pdf")})
    assert r.status_code == 200, r.text
    assert r.json()["deduplicated"] is True
    assert r.json()["document_id"] == str(rival_id)
    with get_session() as s:
        assert s.query(Document).filter(Document.sha256 == sha).count() == 1


@pytest.mark.integration
def test_corrupt_pdf_error_does_not_leak_parser_text(client: TestClient) -> None:
    r = client.post("/v1/documents", files={"file": ("c.pdf", b"%PDF-1.4 but corrupt body", "application/pdf")})
    assert r.status_code == 422
    body = r.json()
    assert body["error"] == "invalid_pdf"
    assert body["detail"] == "This file could not be opened as a PDF. It may be damaged or incomplete."
