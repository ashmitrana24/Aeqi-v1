"""Unit tests for the uncited-sentence safe retry mechanism using FakeProvider."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest

from clauseguard.ask.answer import execute_ask
from clauseguard.ask.chunking import RetrievalChunk
from clauseguard.ask.retrieval import RetrievalResult
from clauseguard.config import Settings
from clauseguard.llm.fake import FakeProvider


@pytest.fixture
def mock_retrieval(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mock retrieve_evidence to return standard contract chunks."""
    chunks = [
        RetrievalChunk(
            chunk_id="14.5",
            clause_id="14.5",
            heading="Assignment",
            text="OEM Partner shall not assign this Agreement without prior written approval from Blue Coat.",
            page_start=1,
            page_end=1,
            word_count=14,
        ),
        RetrievalChunk(
            chunk_id="5.1",
            clause_id="5.1",
            heading="Limitation of Liability",
            text="In no event shall either party's aggregate liability exceed $500,000.",
            page_start=1,
            page_end=1,
            word_count=10,
        ),
    ]
    ret_res = RetrievalResult(
        chunks=chunks,
        scores=[15.0, 10.0],
        is_overview=False,
        overview_block=None,
        has_sufficient_evidence=True,
    )
    monkeypatch.setattr(
        "clauseguard.ask.answer.retrieve_evidence",
        lambda *args, **kwargs: ret_res,
    )


def test_first_answer_uncited_then_cited_accepted_after_retry(
    mock_retrieval: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """First answer has uncited paraphrase sentence then cited quote -> accepted after retry."""
    fake_p = FakeProvider()
    # 1st attempt: uncited paraphrase sentence followed by cited quote
    fake_p.queue_response(
        'OEM Partner may not assign the agreement without Blue Coat\'s approval. '
        'The clause states "OEM Partner shall not assign this Agreement without prior written approval from Blue Coat" [14.5].'
    )
    # 2nd attempt (retry): both sentences cite [14.5]
    fake_p.queue_response(
        'OEM Partner may not assign the agreement without Blue Coat\'s prior written approval [14.5]. '
        'The clause states "OEM Partner shall not assign this Agreement without prior written approval from Blue Coat" [14.5].'
    )
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    cfg = Settings(llm_provider="fake")
    mock_session = MagicMock()
    doc_id = uuid.uuid4()

    res = execute_ask(
        document_id=doc_id,
        question="Can OEM Partner assign this agreement?",
        session=mock_session,
        cfg=cfg,
    )

    assert res.retried is True
    assert res.first_pass_citation_valid is False
    assert res.verification.is_grounded is True
    assert len(res.citations) > 0
    assert "14.5" in [c.clause_id for c in res.citations]


def test_second_answer_also_uncited_stays_unverified(
    mock_retrieval: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Second answer also has uncited paraphrase sentence -> retry fails and result stays unverified."""
    fake_p = FakeProvider()
    # 1st attempt: uncited paraphrase
    fake_p.queue_response(
        'OEM Partner may not assign the agreement without approval. '
        'The clause states "OEM Partner shall not assign this Agreement without prior written approval from Blue Coat" [14.5].'
    )
    # 2nd attempt: still uncited paraphrase
    fake_p.queue_response(
        'OEM Partner may not assign the agreement without approval. '
        'The clause states "OEM Partner shall not assign this Agreement without prior written approval from Blue Coat" [14.5].'
    )
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    cfg = Settings(llm_provider="fake")
    mock_session = MagicMock()
    doc_id = uuid.uuid4()

    res = execute_ask(
        document_id=doc_id,
        question="Can OEM Partner assign this agreement?",
        session=mock_session,
        cfg=cfg,
    )

    assert res.retried is True
    assert res.first_pass_citation_valid is False
    assert res.verification.is_grounded is False
    assert len(res.verification.unsupported_sentences) > 0


def test_abstention_answers_never_retried(
    mock_retrieval: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Standard contractual abstention answers are grounded and must never trigger a retry."""
    fake_p = FakeProvider()
    fake_p.queue_response("The contract does not say what the catering allowance is.")
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    cfg = Settings(llm_provider="fake")
    mock_session = MagicMock()
    doc_id = uuid.uuid4()

    res = execute_ask(
        document_id=doc_id,
        question="What is the catering allowance?",
        session=mock_session,
        cfg=cfg,
    )

    assert res.retried is False
    assert res.first_pass_citation_valid is True
    assert res.verification.is_grounded is True
    assert res.verification.kind == "abstention"
    # Ensure no second call was made to the provider
    assert len(fake_p._scripted_responses) == 0


def test_unknown_cited_id_is_not_retried(
    mock_retrieval: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Answers with unknown/hallucinated clause IDs fail grounding on unknown ID and must NOT be retried under uncited-sentence retry."""
    fake_p = FakeProvider()
    # Mentions [99.9], which is not in the retrieved context
    fake_p.queue_response('The limitation of liability is capped at "$500,000" [99.9].')
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    cfg = Settings(llm_provider="fake")
    mock_session = MagicMock()
    doc_id = uuid.uuid4()

    res = execute_ask(
        document_id=doc_id,
        question="What is the liability cap?",
        session=mock_session,
        cfg=cfg,
    )

    assert res.retried is False
    assert res.first_pass_citation_valid is False
    assert res.verification.is_grounded is False
    assert "99.9" in res.verification.unverified_clause_ids
    # Ensure no second call was made to the provider
    assert len(fake_p._scripted_responses) == 0


def test_unverified_quote_triggers_retry_and_succeeds(
    mock_retrieval: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When a quote fails verification on the first attempt, the model is given one retry and succeeds."""
    fake_p = FakeProvider()
    # 1st attempt: quote has changed word ("completely without" instead of "without prior written approval")
    fake_p.queue_response(
        'The agreement states "OEM Partner shall not assign this Agreement completely without approval" [14.5].'
    )
    # 2nd attempt: quote matches verbatim
    fake_p.queue_response(
        'The agreement states "OEM Partner shall not assign this Agreement without prior written approval" [14.5].'
    )
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    cfg = Settings(llm_provider="fake")
    mock_session = MagicMock()
    doc_id = uuid.uuid4()

    res = execute_ask(
        document_id=doc_id,
        question="Can OEM Partner assign this agreement?",
        session=mock_session,
        cfg=cfg,
    )

    assert res.retried is True
    assert res.first_pass_citation_valid is False
    assert res.verification.is_grounded is True
    assert len(res.verification.unverified_quotes) == 0
    assert len(fake_p._scripted_responses) == 0


def test_unlabelled_monetary_amount_triggers_retry_and_succeeds(
    mock_retrieval: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When first answer contains an unlabelled monetary amount, Ask retries once and accepts the fixed answer."""
    fake_p = FakeProvider()
    # 1st attempt: $750,000 does not appear in chunk ($500,000 is in chunk 14.5) and is not labelled Calculated:
    fake_p.queue_response("The total liability including fee is $750,000 [14.5].")
    # 2nd attempt: fixed with verbatim amount and Calculated: line
    fake_p.queue_response(
        "The liability cap is $500,000 [14.5].\n"
        "Calculated: $500,000 + $250,000 = $750,000"
    )
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    cfg = Settings(llm_provider="fake")
    mock_session = MagicMock()
    doc_id = uuid.uuid4()

    res = execute_ask(
        document_id=doc_id,
        question="What is the total liability?",
        session=mock_session,
        cfg=cfg,
    )

    assert res.retried is True
    assert res.first_pass_citation_valid is False
    assert res.verification.is_grounded is True
    assert len(res.verification.unverified_monetary_amounts) == 0
    assert "$500,000" in res.answer
    assert len(fake_p._scripted_responses) == 0

