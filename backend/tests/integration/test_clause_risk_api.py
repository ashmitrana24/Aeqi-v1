"""Clause risk over the API: real upload, storage, recompute, and what the reader sees."""

from __future__ import annotations

import uuid

import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from clauseguard.config import Settings
from clauseguard.db.models import AnalysisRun, ClauseRiskSummaryRow
from clauseguard.db.session import get_session
from clauseguard.worker.main import Worker

pytestmark = pytest.mark.integration

TERMS = (
    "SERVICES AGREEMENT\n\n"
    "1. TERM.\nThis Agreement starts on January 1, 2026 and shall automatically renew for successive one-year terms.\n\n"
    "2. FEES.\nThe Client shall pay each invoice within thirty (30) days.\n\n"
    "3. INDEMNITY.\nSupplier shall defend, indemnify and hold harmless Client from all third party claims.\n\n"
    "4. TERMINATION.\nClient may terminate this Agreement for convenience upon thirty (30) days written notice.\n\n"
    "5. GOVERNING LAW.\nThis Agreement is governed by the laws of Delaware.\n\n"
    "6. NOTICES.\nNotices must be in writing and sent to the addresses above.\n"
)


def _upload(client: TestClient, cfg: Settings, text: str = TERMS) -> str:
    doc = pymupdf.open()
    if text:
        doc.new_page(width=595, height=842).insert_textbox(pymupdf.Rect(50, 50, 545, 800), text)
    else:
        doc.new_page(width=595, height=842)
    resp = client.post("/v1/documents", files={"file": ("terms.pdf", doc.tobytes(), "application/pdf")})
    assert resp.status_code == 202
    Worker(cfg=cfg).run_once()
    return resp.json()["document_id"]


def test_terms_are_reported_with_source_and_measured_precision(client: TestClient, test_cfg: Settings) -> None:
    doc_id = _upload(client, test_cfg)
    integrity_before = client.get(f"/v1/documents/{doc_id}/risk").json()
    body = client.get(f"/v1/documents/{doc_id}/clause-risk").json()

    assert body["status"] == "assessed"
    items = {i["rule"]: i for i in body["items"]}
    assert {"no_liability_cap", "one_sided_indemnity", "auto_renewal", "one_sided_termination"} <= set(items)
    indemnity = items["one_sided_indemnity"]
    assert (indemnity["status"], indemnity["party"]) == ("flagged", "Supplier")
    assert indemnity["measured_precision"] >= 0.8 and indemnity["measured_on"] >= 15
    assert indemnity["sources"][0]["page"] == 1
    # Too few measured hits: shown, but it must not move the score.
    assert items["one_sided_termination"]["status"] == "possible"
    assert body["score"] == 30 + 30 + 15
    assert "not legal advice" in body["disclaimer"]
    assert client.get(f"/v1/documents/{doc_id}/risk").json() == integrity_before


def test_result_is_stored_and_replaced_when_the_rules_change(client: TestClient, test_cfg: Settings) -> None:
    doc_id = _upload(client, test_cfg)
    first = client.get(f"/v1/documents/{doc_id}/clause-risk").json()
    with get_session() as s:
        row = s.get(ClauseRiskSummaryRow, uuid.UUID(doc_id))
        assert row.score == first["score"]
        row.version, row.score = "0.0.1", 1
        row.summary = {**row.summary, "score": 1}
    assert client.get(f"/v1/documents/{doc_id}/clause-risk").json() == first


def test_unknown_reliability_skips_rules_about_missing_wording(client: TestClient, test_cfg: Settings) -> None:
    doc_id = _upload(client, test_cfg)
    with get_session() as s:
        run = s.execute(select(AnalysisRun).where(
            AnalysisRun.document_id == uuid.UUID(doc_id), AnalysisRun.module == "consistency")).scalar_one()
        run.detector_status = {"error": "boom"}
    body = client.get(f"/v1/documents/{doc_id}/clause-risk").json()
    assert "no_liability_cap" in body["checks_skipped"]
    assert "no_liability_cap" not in {i["rule"] for i in body["items"]}


def test_scanned_document_is_not_assessed(client: TestClient, test_cfg: Settings) -> None:
    body = client.get(f"/v1/documents/{_upload(client, test_cfg, text='')}/clause-risk").json()
    assert (body["status"], body["score"], body["band"]) == ("not_assessed", None, None)


def test_unknown_document_is_404(client: TestClient) -> None:
    assert client.get(f"/v1/documents/{uuid.uuid4()}/clause-risk").status_code == 404
