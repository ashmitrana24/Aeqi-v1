"""PDF validation during upload must not freeze the API for other requests."""

from __future__ import annotations

import time
from typing import Any

import anyio
import httpx
import pymupdf
import pytest
from fastapi.testclient import TestClient

from tests.integration.test_upload_pipeline import _make_pdf

DELAY = 1.5


@pytest.mark.integration
def test_healthz_responsive_during_slow_pdf_validation(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_open = pymupdf.open

    def slow_open(*a: Any, **k: Any) -> Any:
        time.sleep(DELAY)  # stands in for a large or complex PDF
        return real_open(*a, **k)

    monkeypatch.setattr("clauseguard.api.routes.pymupdf.open", slow_open)
    pdf = _make_pdf("1. Term\nTwo years.\n\n2. Fees\nMonthly.")

    async def run() -> float:
        transport = httpx.ASGITransport(app=client.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://localhost:3000",
                                     cookies=dict(client.cookies), headers=dict(client.headers)) as ac:
            ms = -1.0

            async def upload() -> None:
                r = await ac.post("/v1/documents", files={"file": ("a.pdf", pdf, "application/pdf")})
                assert r.status_code == 202

            async def health() -> None:
                nonlocal ms
                t0 = time.perf_counter()
                await anyio.sleep(0.3)
                assert (await ac.get("/healthz")).status_code == 200
                ms = (time.perf_counter() - t0) * 1000 - 300

            async with anyio.create_task_group() as tg:
                tg.start_soon(upload)
                tg.start_soon(health)
            return ms

    ms = anyio.run(run)
    assert ms < 700, f"/healthz took {ms:.0f} ms during PDF validation (event loop blocked)"
