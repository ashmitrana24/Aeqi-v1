"""An answer cut off at the output length limit is retried, and never shown as complete."""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from typing import Any
from unittest.mock import MagicMock

import httpx
import pytest

from clauseguard.ask.answer import CUT_OFF_NOTE, CUT_OFF_REASON, execute_ask
from clauseguard.ask.chunking import RetrievalChunk
from clauseguard.ask.retrieval import RetrievalResult
from clauseguard.config import Settings
from clauseguard.llm import AnthropicProvider, LLMResponse, LLMTruncatedError, OpenAICompatProvider
from clauseguard.llm.fake import FakeProvider

CLAUSE = "The lessee shall pay for the unexpired lock-in period."
GOOD = f'No. The clause states "{CLAUSE}" [32.1].'


def _openai(text: str, reason: str) -> dict[str, Any]:
    return {"choices": [{"message": {"content": text}, "finish_reason": reason}], "usage": {"completion_tokens": 10}}


def _anthropic(text: str, reason: str) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "stop_reason": reason, "usage": {"output_tokens": 10}}


PROVIDERS = [
    pytest.param(OpenAICompatProvider, _openai, "length", "stop", id="openai"),
    pytest.param(AnthropicProvider, _anthropic, "max_tokens", "end_turn", id="anthropic"),
]


def _serve(monkeypatch: pytest.MonkeyPatch, replies: list[Any]) -> list[int]:
    """Answer each request with the next reply. Returns the list of max_tokens values asked for."""
    limits: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        limits.append(json.loads(request.content)["max_tokens"])
        reply = replies[len(limits) - 1]
        return httpx.Response(200, text=reply) if isinstance(reply, str) else httpx.Response(200, json=reply)

    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr("time.sleep", lambda _s: None)
    return limits


@pytest.mark.parametrize(("cls", "body", "cut", "done"), PROVIDERS)
@pytest.mark.parametrize("first_text", ["Half an ans", ""])
def test_cut_off_reply_is_retried_with_twice_the_limit(
    monkeypatch: pytest.MonkeyPatch, cls: Any, body: Callable[..., Any], cut: str, done: str, first_text: str
) -> None:
    limits = _serve(monkeypatch, [body(first_text, cut), body("Whole answer.", done)])
    resp = cls(api_key="k", max_tokens=100).generate("q")
    assert limits == [100, 200]
    assert (resp.content, resp.truncated, resp.token_count) == ("Whole answer.", False, 20)


@pytest.mark.parametrize(("cls", "body", "cut", "done"), PROVIDERS)
def test_reply_cut_off_twice_is_reported(
    monkeypatch: pytest.MonkeyPatch, cls: Any, body: Callable[..., Any], cut: str, done: str
) -> None:
    limits = _serve(monkeypatch, [body("Half", cut), body("Half again", cut)])
    resp = cls(api_key="k", max_tokens=100).generate("q")
    assert limits == [100, 200]
    assert resp.truncated


def test_explicit_limit_is_used_once(monkeypatch: pytest.MonkeyPatch) -> None:
    limits = _serve(monkeypatch, [_openai("Half", "length")])
    assert OpenAICompatProvider(api_key="k", max_tokens=100).generate("q", max_tokens=300).truncated
    assert limits == [300]


@pytest.mark.parametrize(
    ("cls", "events"),
    [
        (
            OpenAICompatProvider,
            [
                {"choices": [{"delta": {"content": "Half"}, "finish_reason": None}]},
                {"choices": [{"delta": {}, "finish_reason": "length"}]},
            ],
        ),
        (
            AnthropicProvider,
            [
                {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Half"}},
                {"type": "message_delta", "delta": {"stop_reason": "max_tokens"}},
            ],
        ),
    ],
)
def test_cut_off_stream_sends_its_text_then_raises(
    monkeypatch: pytest.MonkeyPatch, cls: Any, events: list[dict[str, Any]]
) -> None:
    _serve(monkeypatch, ["".join(f"data: {json.dumps(e)}\n\n" for e in events)])
    got: list[str] = []
    with pytest.raises(LLMTruncatedError):
        for piece in cls(api_key="k").stream("q"):
            got.append(piece)
    assert got == ["Half"]


class ScriptedProvider(FakeProvider):
    """Returns (text, stop_reason) pairs in order."""

    def __init__(self, *replies: tuple[str, str]) -> None:
        super().__init__()
        self.replies = list(replies)

    def generate(self, *_a: Any, **_k: Any) -> LLMResponse:
        text, reason = self.replies.pop(0)
        return LLMResponse(content=text, token_count=5, latency_ms=1, model="fake", stop_reason=reason)


def _ask(monkeypatch: pytest.MonkeyPatch, provider: FakeProvider) -> Any:
    chunk = RetrievalChunk(
        chunk_id="32.1", clause_id="32.1", heading="Lock-in", text=CLAUSE, page_start=1, page_end=1, word_count=9
    )
    result = RetrievalResult(chunks=[chunk], scores=[1.0], overview_block="")
    monkeypatch.setattr("clauseguard.ask.answer.retrieve_evidence", lambda *a, **k: result)
    monkeypatch.setattr("clauseguard.ask.answer.get_open_integrity_findings", lambda *a, **k: [])
    return execute_ask(
        uuid.uuid4(), "Can the lessee end the lease early?",
        session=MagicMock(), cfg=Settings(llm_provider="fake"), provider=provider,
    )


def test_cut_off_answer_is_never_verified_and_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    provider = ScriptedProvider(("The lessee cannot leave", "length"), (GOOD, "stop"))
    res = _ask(monkeypatch, provider)
    assert CUT_OFF_NOTE in res.answer
    assert res.verification.is_grounded is False
    assert CUT_OFF_REASON in res.verification.warnings
    assert len(provider.replies) == 1, "a cut-off draft must not trigger the citation retry"


def test_cut_off_citation_retry_does_not_replace_a_complete_draft(monkeypatch: pytest.MonkeyPatch) -> None:
    """The real failure: a two-word fragment beat a full draft because it had fewer citation issues."""
    draft = "The lessee cannot leave early. The lessee must pay for the rest of the period."
    res = _ask(monkeypatch, ScriptedProvider((draft, "stop"), ('"Twelve (12) months', "length")))
    assert res.answer.startswith("The lessee cannot leave early.")
    assert "Twelve" not in res.answer
    assert res.retried is True


def test_cut_off_answer_with_valid_citations_is_still_unverified(monkeypatch: pytest.MonkeyPatch) -> None:
    res = _ask(monkeypatch, ScriptedProvider((GOOD, "length")))
    assert res.verification.is_grounded is False
    assert [c.clause_id for c in res.citations] == ["32.1"]


def test_complete_answer_is_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    res = _ask(monkeypatch, ScriptedProvider((GOOD, "stop")))
    assert res.answer == GOOD
    assert res.verification.is_grounded is True
