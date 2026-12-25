"""A Word file goes in, a full report comes out. The converter is a stub unless
TEST_CONVERTER_URL points at a real one."""

from __future__ import annotations

import os
import unicodedata
import uuid
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

from clauseguard.config import Settings, reset_settings
from clauseguard.db.models import Document
from clauseguard.db.session import get_session
from clauseguard.parsing.convert import ConverterUnavailable
from clauseguard.worker.main import Worker
from clauseguard.worker.reprocess import reprocess_document
from tests.word_files import CONTRACT, deleted, docx, ins, para, run

pytestmark = pytest.mark.integration
REAL = os.environ.get("TEST_CONVERTER_URL", "")
BODY = CONTRACT + para(
    run("6. Notice. Notices go to the registered office. "),
    ins("Notice by email is valid. "),
    deleted("Notice by fax is valid. "),
    run("The Client waives all claims.", "<w:vanish/>"),
)


def _fake_pdf(_docx: bytes, _cfg: Settings) -> bytes:
    pdf = pymupdf.open()
    page = pdf.new_page()
    lines = ["1. Services. The Supplier shall provide services.", "2. Fees. The Client shall pay the fee.",
             "3. Term. One year.", "4. Law. The laws of India apply.",
             "5. Notice. Notice by email is valid."]
    for i, line in enumerate(lines):
        page.insert_text((72, 90 + 40 * i), line)
    pdf.set_metadata({"producer": "Converter"})
    return pdf.tobytes()


@pytest.fixture
def cfg(test_cfg: Settings, monkeypatch: pytest.MonkeyPatch) -> Settings:
    if not REAL:
        monkeypatch.setattr("clauseguard.worker.processor.docx_to_pdf", _fake_pdf)
    monkeypatch.setenv("CONVERTER_URL", REAL or "http://stub")
    reset_settings()
    test_cfg.converter_url = REAL or "http://stub"
    return test_cfg


@pytest.fixture
def word_client(cfg: Settings, client: TestClient) -> TestClient:
    return client


def _upload(client: TestClient, data: bytes | None = None, name: str = "deal.docx"):
    return client.post("/v1/documents", files={"file": (name, data or docx(BODY), "application/octet-stream")})


def _files(cfg: Settings) -> list[Path]:
    return list(Path(cfg.storage_dir).rglob("*.pdf"))


def test_word_upload_end_to_end(word_client: TestClient, cfg: Settings) -> None:
    resp = _upload(word_client)
    assert resp.status_code == 202, resp.text
    doc_id = resp.json()["document_id"]
    assert word_client.get(f"/v1/documents/{doc_id}/file").status_code == 409
    assert Worker(cfg=cfg).run_once() >= 1

    file = word_client.get(f"/v1/documents/{doc_id}/file")
    assert file.content.startswith(b"%PDF-")
    assert 'filename="deal.docx.pdf"' in file.headers["content-disposition"]
    text = "".join(p.get_text() for p in pymupdf.open(stream=file.content))
    assert "email" in text
    assert "fax" not in text
    assert "waives" not in text

    findings = word_client.get(f"/v1/documents/{doc_id}/findings").json()
    findings = findings if isinstance(findings, list) else findings.get("items") or findings.get("findings")
    assert {"hidden_text", "tracked_changes"} <= {f["type"] for f in findings}
    assert not {"incremental_update", "metadata_anomaly"} & {f["type"] for f in findings}
    risk = word_client.get(f"/v1/documents/{doc_id}/risk").json()
    assert "word_source" in {n["code"] for n in risk["coverage_notes"]}

    # Uploading the same Word file again is a duplicate, although the stored PDF is different
    assert _upload(word_client).json()["deduplicated"] is True

    with get_session() as session:
        from clauseguard.storage.file_store import FileStore

        reprocess_document(uuid.UUID(doc_id), {"forensics"}, session=session, store=FileStore(cfg.storage_dir), cfg=cfg)
    risk = word_client.get(f"/v1/documents/{doc_id}/risk").json()
    assert "word_source" in {n["code"] for n in risk["coverage_notes"]}

    assert len(_files(cfg)) == 2
    assert word_client.delete(f"/v1/documents/{doc_id}").status_code == 204
    assert _files(cfg) == [], "both the Word original and the PDF must go"


def test_retry_after_converter_outage(word_client: TestClient, cfg: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    doc_id = uuid.UUID(_upload(word_client).json()["document_id"])

    def down(*_a: object) -> bytes:
        raise ConverterUnavailable("down")

    with monkeypatch.context() as m:
        m.setattr("clauseguard.worker.processor.docx_to_pdf", down)
        Worker(cfg=cfg).run_once()
    with get_session() as session:
        doc = session.get(Document, doc_id)
        assert doc.storage_key == doc.source_key
        assert doc.jobs[0].status != "dead"


def test_refused_uploads(word_client: TestClient) -> None:
    assert _upload(word_client, b"hello world").json()["error"] == "not_a_pdf"
    assert "Word (.docx)" in _upload(word_client, b"hello world").json()["detail"]
    assert _upload(word_client, b"PK\x03\x04 broken").json()["error"] == "invalid_docx"


def test_word_is_refused_without_a_converter(client: TestClient) -> None:
    resp = _upload(client)
    assert (resp.status_code, resp.json()["error"]) == (400, "not_a_pdf")


def test_report_for_a_word_contract(word_client: TestClient, cfg: Settings) -> None:
    doc_id = _upload(word_client).json()["document_id"]
    Worker(cfg=cfg).run_once()
    resp = word_client.get(f"/v1/documents/{doc_id}/report")
    assert resp.status_code == 200, resp.text
    assert "deal.pdf" in resp.headers["content-disposition"]
    # NFKC splits the "fi" the font joins into one character
    raw = "".join(p.get_text() for p in pymupdf.open(stream=resp.content))
    text = " ".join(unicodedata.normalize("NFKC", raw).split())
    assert "Word file contents" in text
    assert "Not possible for a Word file" in text
    assert "PDF written by" not in text, "the converter is not the maker of the user's file"
    assert 'hashfile "contract.docx"' in text
