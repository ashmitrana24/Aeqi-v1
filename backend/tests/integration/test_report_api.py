"""Downloading the PDF report: a real upload, analysed by the worker, read back as text."""

from __future__ import annotations

import unicodedata
import uuid
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

from clauseguard.auth.passwords import hash_password
from clauseguard.config import Settings
from clauseguard.db.models import Document, User
from clauseguard.db.session import get_session
from clauseguard.worker.main import Worker
from tests.report_contract import contract_pdf

pytestmark = pytest.mark.integration


def _upload(client: TestClient, data: bytes, name: str = "services.pdf") -> str:
    resp = client.post("/v1/documents", files={"file": (name, data, "application/pdf")})
    assert resp.status_code == 202, resp.text
    return resp.json()["document_id"]


def _report_text(client: TestClient, doc_id: str) -> str:
    resp = client.get(f"/v1/documents/{doc_id}/report")
    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"] == "application/pdf"
    with pymupdf.open(stream=resp.content, filetype="pdf") as doc:
        # NFKC splits the joined "fi" character that the font uses.
        return " ".join(unicodedata.normalize("NFKC", " ".join(page.get_text() for page in doc)).split())


def test_report_contains_every_result_the_app_shows(client: TestClient, test_cfg: Settings, tmp_path: Path) -> None:
    doc_id = _upload(client, contract_pdf(tmp_path))
    Worker(cfg=test_cfg).run_once()
    text = _report_text(client, doc_id)
    base = f"/v1/documents/{doc_id}"
    risk, terms = client.get(f"{base}/risk").json(), client.get(f"{base}/clause-risk").json()

    assert f"{risk['score']}/100" in text and f"{terms['score']}/100" in text
    findings = client.get(f"{base}/findings").json()["items"]
    assert {"hidden_text", "incremental_update", "figure_words_mismatch"} <= {f["type"] for f in findings}
    for f in findings:
        assert " ".join(f["title"].split()) in text
    for item in terms["items"]:
        assert item["title"] in text
    # The exact words that were hidden or changed are quoted.
    assert "Hidden words: The Client waives all claims against the Supplier." in text
    assert "Removed on page 1: 30 days of receipt." in text
    assert "60 days of receipt" in text
    assert client.get(base).json()["sha256"][:32] in text
    assert "not legal advice" in text


def test_report_is_a_download_with_a_safe_name(client: TestClient, test_cfg: Settings, tmp_path: Path) -> None:
    doc_id = _upload(client, contract_pdf(tmp_path), name='a"; x=\u20b9.pdf')
    with get_session() as s:
        s.get(Document, uuid.UUID(doc_id)).original_filename = 'a"\r\nX-Bad: 1 \u20b9.pdf'
    Worker(cfg=test_cfg).run_once()
    headers = client.get(f"/v1/documents/{doc_id}/report").headers
    assert headers["content-disposition"] == 'attachment; filename="Aeqi report - a_X-Bad_ 1 _.pdf"'
    assert "x-bad" not in headers
    assert "no-store" in headers["cache-control"]


def test_no_report_before_the_analysis_finishes(client: TestClient, tmp_path: Path) -> None:
    doc_id = _upload(client, contract_pdf(tmp_path))
    assert client.get(f"/v1/documents/{doc_id}/report").status_code == 409


def test_scanned_document_is_never_reported_as_safe(client: TestClient, test_cfg: Settings) -> None:
    with pymupdf.open() as blank:
        blank.new_page()
        doc_id = _upload(client, blank.tobytes())
    Worker(cfg=test_cfg).run_once()
    text = _report_text(client, doc_id)
    assert "NOT ASSESSED" in text
    assert "This review is not complete." in text
    assert "not because the terms are safe" in text


def test_another_users_report_is_404(client: TestClient, tmp_path: Path) -> None:
    doc_id = _upload(client, contract_pdf(tmp_path))
    with get_session() as s:
        other = User(email="other@example.com", password_hash=hash_password("Password123!Valid"))
        s.add(other)
        s.flush()
        s.get(Document, uuid.UUID(doc_id)).user_id = other.id
    assert client.get(f"/v1/documents/{doc_id}/report").status_code == 404
