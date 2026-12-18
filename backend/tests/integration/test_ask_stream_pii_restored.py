"""Streamed answers must show restored identifiers, never redaction placeholders."""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from clauseguard.config import Settings
from clauseguard.llm.fake import FakeProvider
from clauseguard.worker.main import Worker
from tests.integration.test_hidden_text_e2e import build_contract_pdf

PH, REAL = "[EMAIL_REDACTED_1]", "legal@acme.example"


@pytest.mark.integration
def test_stream_deltas_and_done_have_restored_pii(
    client: TestClient, test_cfg: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = FakeProvider()
    fake.queue_response(f"Notices go to {PH}.\nThe total fee is Rs. 18,50,000 [2].")
    monkeypatch.setattr("clauseguard.api.ask_routes.get_provider", lambda _cfg: fake)
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake)
    monkeypatch.setattr(
        "clauseguard.api.ask_routes.redact_sensitive_pii", lambda prompt: (prompt, {PH: REAL})
    )
    doc_id = client.post(
        "/v1/documents", files={"file": ("c.pdf", build_contract_pdf("clean"), "application/pdf")}
    ).json()["document_id"]
    assert Worker(cfg=test_cfg).run_once() >= 1

    deltas: list[str] = []
    done: dict[str, Any] = {}
    event = ""
    with client.stream("POST", f"/v1/documents/{doc_id}/ask",
                       json={"question": "What is the fee?", "stream": True}) as resp:
        for line in resp.iter_lines():
            line = line.strip()
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:") and event in ("delta", "done"):
                payload = json.loads(line[5:].strip())
                if event == "delta":
                    deltas.append(payload["text"])
                else:
                    done = payload

    streamed = "".join(deltas)
    assert PH not in streamed and REAL in streamed
    assert PH not in done.get("answer", "") and REAL in done.get("answer", "")
