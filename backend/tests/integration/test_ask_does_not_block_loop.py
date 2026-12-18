"""A slow LLM call during Ask must not freeze the API for other requests."""

from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any

import anyio
import httpx
import pytest
from fastapi.testclient import TestClient

from clauseguard.config import Settings
from clauseguard.llm.fake import FakeProvider
from clauseguard.worker.main import Worker
from tests.integration.test_hidden_text_e2e import build_contract_pdf

LLM_DELAY = 1.5


class SlowProvider(FakeProvider):
    def generate(self, *args: Any, **kwargs: Any) -> Any:
        time.sleep(LLM_DELAY)
        return super().generate(*args, **kwargs)

    def stream(self, *args: Any, **kwargs: Any) -> Iterator[str]:
        time.sleep(LLM_DELAY)
        yield from super().stream(*args, **kwargs)


def _ready_doc(client: TestClient, test_cfg: Settings, monkeypatch: pytest.MonkeyPatch) -> str:
    slow = SlowProvider()
    monkeypatch.setattr("clauseguard.api.ask_routes.get_provider", lambda _cfg: slow)
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: slow)
    doc_id = client.post(
        "/v1/documents", files={"file": ("c.pdf", build_contract_pdf("clean"), "application/pdf")}
    ).json()["document_id"]
    assert Worker(cfg=test_cfg).run_once() >= 1
    return doc_id


async def _health_latency_during_ask(client: TestClient, doc_id: str, stream: bool) -> float:
    transport = httpx.ASGITransport(app=client.app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://localhost:3000",
        cookies=dict(client.cookies), headers=dict(client.headers),
    ) as ac:
        health_ms = -1.0

        async def ask() -> None:
            r = await ac.post(f"/v1/documents/{doc_id}/ask", json={"question": "What is the fee?", "stream": stream})
            assert r.status_code == 200
            await r.aread()

        async def health() -> None:
            nonlocal health_ms
            # Measure from a fixed start: if the loop is blocked, even waking from
            # this sleep is delayed, so timing only the request would hide the freeze.
            t0 = time.perf_counter()
            await anyio.sleep(0.3)  # let the Ask reach the LLM call
            r = await ac.get("/healthz")
            health_ms = (time.perf_counter() - t0) * 1000 - 300
            assert r.status_code == 200

        async with anyio.create_task_group() as tg:
            tg.start_soon(ask)
            tg.start_soon(health)
        return health_ms


@pytest.mark.integration
@pytest.mark.parametrize("stream", [False, True])
def test_healthz_responsive_while_ask_waits_on_llm(
    client: TestClient, test_cfg: Settings, monkeypatch: pytest.MonkeyPatch, stream: bool
) -> None:
    doc_id = _ready_doc(client, test_cfg, monkeypatch)
    ms = anyio.run(_health_latency_during_ask, client, doc_id, stream)
    assert ms < 700, f"/healthz took {ms:.0f} ms while Ask waited on the LLM (event loop blocked)"
