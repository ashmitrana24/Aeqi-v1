"""A streamed answer that hits the length limit is replaced by a full one, or marked incomplete."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from clauseguard.ask.answer import CUT_OFF_NOTE, CUT_OFF_REASON
from clauseguard.config import Settings
from clauseguard.llm import LLMResponse, LLMTruncatedError
from clauseguard.llm.fake import FakeProvider
from clauseguard.worker.main import Worker
from tests.integration.test_hidden_text_e2e import build_contract_pdf


class CutOffStream(FakeProvider):
    def __init__(self, second_reason: str) -> None:
        super().__init__()
        self.second_reason = second_reason
        self.second_limit: int | None = None

    def stream(self, *_a: Any, **_k: Any) -> Iterator[str]:
        yield "The fee is"
        raise LLMTruncatedError("cut off")

    def generate(self, *_a: Any, max_tokens: int | None = None, **_k: Any) -> LLMResponse:
        self.second_limit = max_tokens
        return LLMResponse("Full second answer.", 3, 1, "fake", self.second_reason)


@pytest.mark.integration
@pytest.mark.parametrize("second_reason", ["stop", "length"])
def test_cut_off_stream(
    client: TestClient, test_cfg: Settings, monkeypatch: pytest.MonkeyPatch, second_reason: str
) -> None:
    provider = CutOffStream(second_reason)
    monkeypatch.setattr("clauseguard.api.ask_routes.get_provider", lambda _cfg: provider)
    doc_id = client.post(
        "/v1/documents", files={"file": ("c.pdf", build_contract_pdf("clean"), "application/pdf")}
    ).json()["document_id"]
    assert Worker(cfg=test_cfg).run_once() >= 1

    body = client.post(f"/v1/documents/{doc_id}/ask", json={"question": "What is the fee?", "stream": True}).text
    done = json.loads(body.split("event: done\ndata: ")[1].split("\n\n")[0])

    assert provider.second_limit is not None
    if second_reason == "stop":
        assert done["answer"].startswith("Full second answer.")
        assert "The fee is" not in done["answer"]
        assert CUT_OFF_NOTE not in done["answer"]
    else:
        assert done["answer"].startswith("The fee is")
        assert CUT_OFF_NOTE in done["answer"]
        assert done["verified"] is False
        assert CUT_OFF_REASON in done["unverified_reasons"]
