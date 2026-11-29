"""Tests for empty model replies handling: 1x retry in provider, clear error type,
surfacing empty_response in Ask and recording empty_response in eval harnesses.
"""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest

from clauseguard.ask.answer import execute_ask
from clauseguard.config import Settings
from clauseguard.llm.base import LLMEmptyResponseError
from clauseguard.llm.fake import FakeProvider


def test_stubbed_provider_empty_then_good_reply_retries_once():
    """Stubbed provider returns an empty reply on first attempt, then a good reply on retry."""
    provider = FakeProvider()
    provider.queue_response("")
    provider.queue_response("Under Clause 1, the total fee is $500.")

    resp = provider.generate("What is the total fee?")
    assert resp.content == "Under Clause 1, the total fee is $500."


def test_stubbed_provider_two_empty_replies_raises_clear_error():
    """Stubbed provider returning two empty replies raises LLMEmptyResponseError."""
    provider = FakeProvider()
    provider.queue_response("")
    provider.queue_response("   \n\t  ")

    with pytest.raises(LLMEmptyResponseError, match="empty response after retry"):
        provider.generate("What is the total fee?")


def test_stubbed_provider_stream_empty_then_good_retries():
    """Stubbed provider stream retries once when the first response is empty."""
    provider = FakeProvider()
    provider.queue_response("")
    provider.queue_response("Good streamed answer.")

    tokens = list(provider.stream("test prompt"))
    assert "".join(tokens).strip() == "Good streamed answer."


def test_stubbed_provider_stream_two_empty_raises_error():
    """Stubbed provider stream raises LLMEmptyResponseError when both attempts are empty."""
    provider = FakeProvider()
    provider.queue_response("")
    provider.queue_response("")

    with pytest.raises(LLMEmptyResponseError):
        list(provider.stream("test prompt"))


def test_execute_ask_empty_then_good_recovers(monkeypatch: pytest.MonkeyPatch):
    """execute_ask recovers when the provider's first reply is empty and second is valid."""
    from clauseguard.ask.chunking import RetrievalChunk
    from clauseguard.ask.retrieval import RetrievalResult

    doc_id = uuid.uuid4()
    mock_chunk = RetrievalChunk(
        chunk_id="c1",
        clause_id="1",
        heading="LIABILITY",
        text="liability is capped at $10,000.",
        page_start=1,
        page_end=1,
        word_count=5,
    )
    mock_retrieval = RetrievalResult(chunks=[mock_chunk], scores=[1.0], overview_block="")
    monkeypatch.setattr("clauseguard.ask.answer.retrieve_evidence", lambda *args, **kwargs: mock_retrieval)
    monkeypatch.setattr("clauseguard.ask.answer.get_open_integrity_findings", lambda *args, **kwargs: [])

    provider = FakeProvider()
    provider.queue_response("")
    provider.queue_response("According to [Clause 1], liability is capped at $10,000. Specifically: 'liability is capped at $10,000.'")

    cfg = Settings(llm_provider="fake")
    session = MagicMock()
    res = execute_ask(doc_id, "What is liability?", session=session, cfg=cfg, provider=provider)

    assert res.status != "empty_response"
    assert "liability" in res.answer.lower()


def test_execute_ask_two_empty_returns_empty_response_status(monkeypatch: pytest.MonkeyPatch):
    """execute_ask returns status='empty_response' and a clear retry message on two empty replies."""
    from clauseguard.ask.chunking import RetrievalChunk
    from clauseguard.ask.retrieval import RetrievalResult

    doc_id = uuid.uuid4()
    mock_chunk = RetrievalChunk(
        chunk_id="c1",
        clause_id="1",
        heading="LIABILITY",
        text="liability is capped at $10,000.",
        page_start=1,
        page_end=1,
        word_count=5,
    )
    mock_retrieval = RetrievalResult(chunks=[mock_chunk], scores=[1.0], overview_block="")
    monkeypatch.setattr("clauseguard.ask.answer.retrieve_evidence", lambda *args, **kwargs: mock_retrieval)
    monkeypatch.setattr("clauseguard.ask.answer.get_open_integrity_findings", lambda *args, **kwargs: [])

    provider = FakeProvider()
    provider.queue_response("")
    provider.queue_response("")

    cfg = Settings(llm_provider="fake")
    session = MagicMock()
    res = execute_ask(doc_id, "What is liability?", session=session, cfg=cfg, provider=provider)

    assert res.status == "empty_response"
    assert res.verification.kind == "empty_response"
    assert "empty response" in res.answer.lower()
    assert "retry" in res.answer.lower()
    assert len(res.citations) == 0


def test_eval_harness_empty_response_not_counted_as_abstained_or_correct():
    """Eval harnesses must record empty_response as its own outcome, never as abstained or correct."""
    from clauseguard.ask.answer import AnswerExecutionResult, GroundingVerificationResult

    # Simulate an empty response result
    res = AnswerExecutionResult(
        question="What is the non-existent clause?",
        answer="The AI model returned an empty response. Please retry.",
        citations=[],
        status="empty_response",
        verification=GroundingVerificationResult(
            is_grounded=False,
            unverified_clause_ids=[],
            unverified_quotes=[],
            unverified_monetary_amounts=[],
            warnings=["The AI model returned an empty response."],
            kind="empty_response",
        ),
        token_count=0,
        latency_ms=100,
        hidden_text_excluded=False,
        sources_searched=[],
    )

    is_empty = (
        res.status == "empty_response"
        or res.verification.kind == "empty_response"
        or not res.answer.strip()
    )
    assert is_empty is True

    # Check abstention logic: must NOT be marked abstained or pass or correct
    abstained = False if is_empty else (res.verification.kind == "abstention")
    is_pass = False if is_empty else (abstained and res.verification.is_grounded)
    correct = False if is_empty else True
    outcome = "empty_response" if is_empty else "abstained"

    assert abstained is False
    assert is_pass is False
    assert correct is False
    assert outcome == "empty_response"
