"""If clause labelling runs out of time, the report must say so instead of showing "ok"."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from clauseguard.clauses.model import label_clauses
from clauseguard.config import Settings
from clauseguard.db.models import AnalysisRun, DocumentAttributeRow
from clauseguard.db.session import get_session
from clauseguard.worker.main import Worker
from tests.integration.test_hidden_text_e2e import build_contract_pdf


@pytest.mark.integration
@pytest.mark.parametrize("out_of_time", [False, True])
def test_unlabelled_clauses_are_reported(
    client: TestClient, test_cfg: Settings, monkeypatch: pytest.MonkeyPatch, out_of_time: bool
) -> None:
    if out_of_time:
        monkeypatch.setattr(
            "clauseguard.worker.processor.label_clauses", lambda clauses, _budget: label_clauses(clauses[:1])
        )
    doc_id = client.post(
        "/v1/documents", files={"file": ("c.pdf", build_contract_pdf("clean"), "application/pdf")}
    ).json()["document_id"]
    assert Worker(cfg=test_cfg).run_once() >= 1

    with get_session() as session:
        run = session.execute(
            select(AnalysisRun).where(AnalysisRun.document_id == uuid.UUID(doc_id), AnalysisRun.module == "clauses")
        ).scalar_one()
        status, error = run.status, run.error
        attributes = session.execute(
            select(DocumentAttributeRow).where(DocumentAttributeRow.document_id == uuid.UUID(doc_id))
        ).scalar_one_or_none()
    assert attributes is not None, "key terms do not depend on every clause being labelled"

    notes = [n["message"] for n in client.get(f"/v1/documents/{doc_id}/risk").json()["coverage_notes"]]
    if out_of_time:
        assert status == "partial"
        assert error.startswith("Only the first 1 of ")
        assert any("Only the first 1 of " in n for n in notes)
    else:
        assert (status, error) == ("ok", None)
        assert not any("labelled before the time limit" in n for n in notes)
