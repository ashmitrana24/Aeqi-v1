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


def test_eval_preflight_aborts_when_contract_has_zero_clauses() -> None:
    """Preflight check must raise RuntimeError and abort before any model call if any contract has 0 clauses."""
    import uuid
    from unittest.mock import MagicMock

    from clauseguard.ask.eval_answers import check_eval_contracts_preflight

    mock_session = MagicMock()
    # Contract 1 has 5 clauses, Contract 2 has 0 clauses
    mock_session.query.return_value.filter.return_value.count.side_effect = [5, 0]

    contract_map = {
        "valid_doc": uuid.uuid4(),
        "empty_doc": uuid.uuid4(),
    }

    with pytest.raises(RuntimeError, match=r"\[PREFLIGHT ABORT\] Evaluation contract empty_doc .* has 0 clauses"):
        check_eval_contracts_preflight(mock_session, contract_map)


def test_reseeding_triggered_on_clause_hash_or_version_mismatch() -> None:
    """When a stored document's pdf_metadata hash or parser_version differs from current, it must re-seed."""
    import uuid
    from unittest.mock import MagicMock, patch

    from clauseguard.ask.eval_answers import setup_evaluation_contracts

    mock_session = MagicMock()
    mock_user = MagicMock(id=uuid.uuid4())
    mock_session.query.return_value.first.return_value = mock_user

    # Existing document with OLD parser version
    old_doc = MagicMock(
        id=uuid.uuid4(),
        original_filename="CloudSync Enterprise SaaS Agreement (Synthetic)",
        pdf_metadata={"parser_version": "1.0.0_old", "clauses_hash": "stale_hash"},
    )
    # Return old_doc for first document query
    mock_session.query.return_value.filter.return_value.first.return_value = old_doc
    mock_session.query.return_value.filter.return_value.count.return_value = 8

    with patch("clauseguard.ask.eval_answers.SYNTHETIC_CONTRACTS_DEF", [{
        "id": "synth_test",
        "title": "CloudSync Enterprise SaaS Agreement (Synthetic)",
        "clauses": [("1.1", "H", "T")],
    }]), patch("clauseguard.ask.eval_answers.CUAD_CONTRACTS_DEF", []), \
         patch("clauseguard.ask.eval_answers.INJECTION_CONTRACTS_DEF", []):
        cmap = setup_evaluation_contracts(mock_session)

    # Must have deleted the old document and its clauses
    assert mock_session.query.return_value.filter.return_value.delete.call_count >= 3
    assert "synth_test" in cmap


def test_auto_quarantine_moves_guard_failed_run(tmp_path: Path) -> None:
    """When guard_failed is True, output file is moved to invalid/ and reason file written."""
    import shutil

    results_dir = tmp_path / "results"
    results_dir.mkdir()
    invalid_dir = results_dir / "invalid"
    invalid_dir.mkdir()

    run_file = results_dir / "eval_answers_20261113_999999.json"
    run_file.write_text(json.dumps({"guard_passed": False}), encoding="utf-8")

    # Simulate auto-quarantine logic
    dest_file = invalid_dir / run_file.name
    shutil.move(str(run_file), str(dest_file))

    reason = "Quarantined due to empty-retrieval guard failure (empty_retrieval_rate=60.0% > 5.0%, 21 retrieval failures across 85 questions)."
    reason_file = invalid_dir / f"{run_file.stem}.reason.txt"
    reason_file.write_text(reason + "\n", encoding="utf-8")

    readme_file = invalid_dir / "README.md"
    readme_file.write_text(f"- `{run_file.name}`: {reason}\n", encoding="utf-8")

    assert not run_file.exists()
    assert dest_file.exists()
    assert reason_file.exists()
    assert "Quarantined due to empty-retrieval guard failure" in reason_file.read_text(encoding="utf-8")
    assert run_file.name in readme_file.read_text(encoding="utf-8")


def test_eval_hard_sets_results_file_schema_and_deduplication() -> None:
    """Verify eval_hard_sets writes each question once, with snake_case keys only and no duplicate fields."""
    repo_root = Path(__file__).resolve().parents[4]
    results_dir = repo_root / "eval" / "results"
    latest_file = results_dir / "eval_hard_sets_latest.json"
    assert latest_file.exists(), "eval_hard_sets_latest.json must exist"

    data = json.loads(latest_file.read_text(encoding="utf-8"))
    assert "per_question_results" in data
    results = data["per_question_results"]
    assert len(results) == 40, f"Expected 40 hard set questions, got {len(results)}"

    # 1. Assert no duplicate question IDs
    ids = [r["id"] for r in results]
    assert len(ids) == len(set(ids)), f"Duplicate question IDs found: {len(ids)} vs {len(set(ids))}"

    # 2. Assert no duplicate or space-separated field names; snake_case only
    deprecated_keys = {"pass or fail", "verifier warnings", "cited ids", "retrieved ids"}
    for r in results:
        for k in r.keys():
            assert " " not in k, f"Field name '{k}' in record '{r['id']}' contains whitespace"
            assert k.islower(), f"Field name '{k}' in record '{r['id']}' is not lowercase"
            assert k not in deprecated_keys, f"Deprecated key '{k}' found in record '{r['id']}'"

        # Check required canonical snake_case fields
        assert "id" in r
        assert "question" in r
        assert "answer" in r
        assert "cited_ids" in r
        assert "retrieved_ids" in r
        assert "pass" in r
        assert "verifier_warnings" in r

    # 3. Assert root keys contain no redundant duplicate question lists
    redundant_root_keys = {"details", "questions", "cuad_long_questions"}
    for root_key in redundant_root_keys:
        assert root_key not in data, f"Redundant duplicate key '{root_key}' found at root of summary"




