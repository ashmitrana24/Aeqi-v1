"""Compare summary must not return provider error text to the user."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

from clauseguard.compare.summary import explain_changes
from clauseguard.config import Settings
from clauseguard.llm.base import LLMError
from clauseguard.llm.fake import FakeProvider

SECRET = "internal-llm-gateway.example:8443"
CHANGES = [{"id": "c1", "kind": "duration_or_number", "clause_a": "4", "clause_b": "4",
            "old": "thirty (30) days", "new": "fifteen (15) days"}]


class FailingLLM(FakeProvider):
    def __init__(self, first_empty: bool) -> None:
        super().__init__()
        self.calls = 0
        self.first_empty = first_empty

    def generate(self, *args: Any, **kwargs: Any) -> Any:
        self.calls += 1
        if self.first_empty and self.calls == 1:
            return SimpleNamespace(content="")  # empty reply -> triggers the retry branch
        raise LLMError(f"Connection error to https://{SECRET}")


def test_first_call_error_hidden() -> None:
    out = explain_changes(CHANGES, Settings(llm_provider="fake"), provider=FailingLLM(first_empty=False))
    assert out["error_reason"] == "provider_error"
    assert SECRET not in json.dumps(out)


def test_retry_error_hidden() -> None:
    llm = FailingLLM(first_empty=True)
    out = explain_changes(CHANGES, Settings(llm_provider="fake"), provider=llm)
    assert llm.calls == 2, "retry branch not exercised"
    assert SECRET not in json.dumps(out)
