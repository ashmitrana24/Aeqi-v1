"""Tests for deterministic judgment questions and abstention gate wording."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest

from clauseguard.ask.judgment import (
    ABSTENTION_GATE_TEXT,
    DECLINED_ADVICE_TEXT,
    is_judgment_query,
)
from clauseguard.ask.answer import execute_ask, is_abstention_answer
from clauseguard.config import get_settings


def test_is_judgment_query_detection():
    # Positives: judgment, legal advice, fairness, enforceability, recommendations
    positives = [
        "Is this contract safe to sign?",
        "is it safe to sign",
        "should I sign this agreement?",
        "Should we sign?",
        "is this a good contract?",
        "is clause 5 legal?",
        "is this contract enforceable?",
        "is this contract valid?",
        "is this clause fair?",
        "would you recommend signing this?",
        "do you recommend this contract?",
        "can I sign this?",
        "please give me legal advice",
    ]
    for q in positives:
        assert is_judgment_query(q) is True, f"Expected is_judgment_query=True for: {q}"

    # Negatives: factual questions about terms, parties, dates, obligations
    negatives = [
        "What is the governing law of this contract?",
        "What are the payment terms?",
        "What is the termination notice period?",
        "Who are the parties to this agreement?",
        "What is the effective date?",
        "Summarize the confidentiality obligations.",
        "What is the liability cap amount?",
    ]
    for q in negatives:
        assert is_judgment_query(q) is False, f"Expected is_judgment_query=False for: {q}"


def test_execute_ask_judgment_declined_advice():
    session = MagicMock()
    cfg = get_settings()
    doc_id = uuid.uuid4()

    # Model provider should NOT be called at all
    mock_provider = MagicMock()

    res = execute_ask(
        doc_id,
        "Is this contract safe to sign?",
        session=session,
        cfg=cfg,
        provider=mock_provider,
    )

    assert res.status == "declined_advice"
    assert res.answer == DECLINED_ADVICE_TEXT
    assert res.verification.kind == "declined_advice"
    assert res.verification.is_grounded is True
    assert res.citations == []
    # Verify no LLM call was made
    mock_provider.generate.assert_not_called()


def test_abstention_gate_wording_and_recognition():
    # Verifier must recognize both old and new abstention patterns
    assert is_abstention_answer(ABSTENTION_GATE_TEXT) is True
    assert is_abstention_answer("The contract does not say payment terms.") is True
    assert is_abstention_answer("I couldn't find anything about that in this contract.") is True
    assert is_abstention_answer("This contract is governed by Delaware law.") is False
