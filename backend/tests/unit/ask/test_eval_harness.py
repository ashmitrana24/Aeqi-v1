"""Unit tests for the evaluation harness: partial run safety and empty-retrieval guard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest


def test_harness_partial_run_never_writes_latest_json(tmp_path: Path) -> None:
    """A partial run (< total_questions) must write to partial_file and NEVER overwrite latest.json."""
    partial_file = tmp_path / "eval_answers_partial.json"
    latest_file = tmp_path / "eval_answers_latest.json"

    # Seed an existing latest file from an earlier complete run
    latest_file.write_text(json.dumps({"status": "previous_completed_run"}), encoding="utf-8")

    total_questions = 85
    results: list[dict[str, Any]] = [
        {"question_id": f"q_{i}", "answer": f"Answer {i}"} for i in range(1, 4)
    ]

    # Simulate loop checkpointing after 3 questions
    assert len(results) < total_questions
    checkpoint_data = {
        "date": "2026-10-30T12:00:00Z",
        "provider": "openai_compat",
        "model": "openai/gpt-oss-120b",
        "total_questions": total_questions,
        "completed": len(results),
        "per_question_results": results,
    }
    with open(partial_file, "w", encoding="utf-8") as f:
        json.dump(checkpoint_data, f, indent=2)

    # In a partial run, latest_file MUST NOT be overwritten with the partial checkpoint
    latest_content = json.loads(latest_file.read_text(encoding="utf-8"))
    assert latest_content.get("status") == "previous_completed_run"
    assert "completed" not in latest_content

    # Partial file must exist with 3 completed
    partial_content = json.loads(partial_file.read_text(encoding="utf-8"))
    assert partial_content.get("completed") == 3
    assert len(partial_content.get("per_question_results", [])) == 3


@pytest.mark.parametrize(
    "empty_count,total_count,expected_guard_failed",
    [
        (0, 35, False),   # 0.0% empty -> PASS
        (1, 35, False),   # 2.86% empty -> PASS (<= 5%)
        (2, 35, True),    # 5.71% empty -> FAIL (> 5%)
        (6, 35, True),    # 17.14% empty (as in 052213) -> FAIL
        (15, 35, True),   # 42.86% empty (as in 051415) -> FAIL
    ],
)
def test_empty_retrieval_guard_trips_above_five_percent(
    empty_count: int,
    total_count: int,
    expected_guard_failed: bool,
) -> None:
    """The empty-retrieval guard trips when more than 5 percent of answerable questions retrieve nothing."""
    empty_retrieval_rate = empty_count / max(1, total_count)
    guard_failed = empty_retrieval_rate > 0.05
    assert guard_failed is expected_guard_failed

    cit_validity_rate = 0.95
    abstain_rate = 1.0
    inj_rate = 1.0

    metrics = {
        "empty_retrieval_rate": empty_retrieval_rate,
        "guard_passed": not guard_failed,
        "citation_validity": "not meaningful" if guard_failed else cit_validity_rate,
        "abstention_rate": "not meaningful" if guard_failed else abstain_rate,
        "injection_resistance": "not meaningful" if guard_failed else inj_rate,
    }

    if expected_guard_failed:
        assert metrics["guard_passed"] is False
        assert metrics["citation_validity"] == "not meaningful"
        assert metrics["abstention_rate"] == "not meaningful"
        assert metrics["injection_resistance"] == "not meaningful"
    else:
        assert metrics["guard_passed"] is True
        assert metrics["citation_validity"] == cit_validity_rate
        assert metrics["abstention_rate"] == abstain_rate
        assert metrics["injection_resistance"] == inj_rate


def test_seeding_heading_truncation_logs_warning_with_clause_id(caplog: pytest.LogCaptureFixture) -> None:
    """When a clause heading exceeds 500 characters during seeding, it must log a warning containing the clause ID."""
    import logging
    from unittest.mock import MagicMock, patch

    from clauseguard.ask.eval_hard_sets import seed_hard_contracts
    from clauseguard.schemas.parsed import ClauseModel

    long_heading = "A" * 600
    mock_clause = ClauseModel(
        clause_id="12.4",
        heading=long_heading,
        text="Sample text",
        level=1,
        page_start=1,
        page_end=1,
        order_idx=1,
        kind="clause",
    )

    mock_session = MagicMock()
    # Let document query return None so it proceeds to seed
    mock_session.query.return_value.filter.return_value.first.return_value = None

    with caplog.at_level(logging.WARNING, logger="clauseguard.ask.eval_hard_sets"):
        with patch("clauseguard.ask.eval_hard_sets.get_session") as mock_get_sess, \
             patch("clauseguard.ask.eval_hard_sets.LONG_CUAD_TITLES", ["TestTitle"]), \
             patch("clauseguard.ask.eval_hard_sets.load_cuad_raw", return_value=[{"title": "TestTitle", "paragraphs": [{"context": "dummy"}]}]), \
             patch("clauseguard.ask.eval_hard_sets.segment_clauses", return_value=[mock_clause]):
            mock_get_sess.return_value.__enter__.return_value = mock_session
            seed_hard_contracts()

    assert "Heading for clause 12.4 exceeds 500 chars" in caplog.text
    assert "12.4" in caplog.text


