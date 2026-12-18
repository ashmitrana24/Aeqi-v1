"""A crashed forensics module must be visible: error run + coverage warning, not silent 'skipped'."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from clauseguard.config import Settings
from clauseguard.db.models import AnalysisRun
from clauseguard.db.session import get_session
from clauseguard.worker import processor
from clauseguard.worker.main import Worker
from tests.integration.test_upload_pipeline import _make_pdf


@pytest.mark.integration
def test_forensics_crash_is_recorded(
    client: TestClient, test_cfg: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(*_a: object, **_k: object) -> None:
        raise RuntimeError("detector exploded")

    monkeypatch.setattr(processor, "analyze", boom)
    doc_id = client.post(
        "/v1/documents",
        files={"file": ("f.pdf", _make_pdf("1. Term\nTwo years.\n\n2. Fees\nMonthly."), "application/pdf")},
    ).json()["document_id"]
    assert Worker(cfg=test_cfg).run_once() >= 1

    with get_session() as s:
        status = s.execute(
            select(AnalysisRun.status).where(AnalysisRun.module == "pdf_forensics")
        ).scalar_one_or_none()
    assert status == "error"

    risk = client.get(f"/v1/documents/{doc_id}/risk").json()
    codes = [n["code"] for n in risk["coverage_notes"]]
    assert "module_run_pdf_forensics_error" in codes

    stages = {s["key"]: s["status"] for s in client.get(
        f"/v1/jobs/{client.get(f'/v1/documents/{doc_id}').json()['latest_job_id']}"
    ).json()["stages"]}
    assert stages["forensics"] == "error"
