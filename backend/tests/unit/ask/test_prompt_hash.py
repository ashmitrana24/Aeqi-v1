"""prompt_hash() must change when either the system prompt or the answer rules change."""

from __future__ import annotations

import pytest

from clauseguard.ask import answer


@pytest.mark.parametrize("name", ["AEQI_SYSTEM_PROMPT", "ANSWER_INSTRUCTIONS"])
def test_prompt_hash_covers_part(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    before = answer.prompt_hash()
    monkeypatch.setattr(answer, name, getattr(answer, name) + " edited")
    assert answer.prompt_hash() != before
