"""Provider/connection error details must never reach the user."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from clauseguard.config import Settings
from clauseguard.llm.base import LLMError
from clauseguard.llm.fake import FakeProvider
from clauseguard.worker.main import Worker
from tests.integration.test_hidden_text_e2e import build_contract_pdf

SECRET = "internal-llm-gateway.example:8443 Authorization rejected"


class BrokenProvider(FakeProvider):
    def generate(self, *args: Any, **kwargs: Any) -> Any:
        raise LLMError(f"Connection error to https://{SECRET}")

    def stream(self, *args: Any, **kwargs: Any) -> Iterator[str]:
        raise LLMError(f"Connection error to https://{SECRET}")
        yield ""  # pragma: no cover


@pytest.mark.integration
@pytest.mark.parametrize("stream", [False, True])
def test_llm_failure_text_not_shown(
    client: TestClient, test_cfg: Settings, monkeypatch: pytest.MonkeyPatch, stream: bool
) -> None:
    broken = BrokenProvider()
    monkeypatch.setattr("clauseguard.api.ask_routes.get_provider", lambda _cfg: broken)
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: broken)
    doc_id = client.post(
        "/v1/documents", files={"file": ("c.pdf", build_contract_pdf("clean"), "application/pdf")}
    ).json()["document_id"]
    assert Worker(cfg=test_cfg).run_once() >= 1

    r = client.post(f"/v1/documents/{doc_id}/ask", json={"question": "What is the fee?", "stream": stream})
    assert r.status_code == 200
    assert "internal-llm-gateway" not in r.text
    assert "Authorization rejected" not in r.text

    conv = client.get(f"/v1/documents/{doc_id}/conversations").json()
    items = conv.get("items", conv) if isinstance(conv, dict) else conv
    detail = client.get(f"/v1/conversations/{items[0]['id']}").text
    assert "internal-llm-gateway" not in detail
