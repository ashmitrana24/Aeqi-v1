"""End to end: an image-only (scanned) PDF must say 'not analysed', not 'no risks found'."""

from __future__ import annotations

import pymupdf
import pytest
from fastapi.testclient import TestClient

from clauseguard.config import Settings
from clauseguard.worker.main import Worker


def _image_only_pdf() -> bytes:
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 260), False)
    pix.set_rect(pix.irect, (235, 235, 235))
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(page.rect, pixmap=pix)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.mark.integration
def test_scanned_pdf_gets_not_analysed_headline(client: TestClient, test_cfg: Settings) -> None:
    r = client.post("/v1/documents", files={"file": ("scan.pdf", _image_only_pdf(), "application/pdf")})
    assert r.status_code == 202
    doc_id = r.json()["document_id"]
    assert Worker(cfg=test_cfg).run_once() >= 1

    doc = client.get(f"/v1/documents/{doc_id}").json()
    assert doc["needs_ocr"] is True

    risk = client.get(f"/v1/documents/{doc_id}/risk").json()
    assert "scanned" in risk["headline"].lower()
    assert "No significant integrity risks" not in risk["headline"]
    assert "needs_ocr" in [n["code"] for n in risk["coverage_notes"]]
