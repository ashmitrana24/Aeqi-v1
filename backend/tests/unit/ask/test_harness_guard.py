"""Tests for evaluation harness guard: metadata integrity and duplicate run quarantine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from clauseguard.ask.eval_answers import (
    PARSER_VERSION,
    check_duplicate_results,
    get_git_commit_hash,
    get_system_prompt_hash,
    is_git_dirty,
)


@pytest.mark.unit
def test_harness_metadata_helpers() -> None:
    """Verify metadata generation helpers return valid values."""
    commit = get_git_commit_hash()
    assert isinstance(commit, str) and len(commit) > 0

    p_hash = get_system_prompt_hash()
    assert isinstance(p_hash, str) and len(p_hash) == 64

    from clauseguard.parsing import PARSER_VERSION as CANONICAL_PARSER_VERSION

    assert PARSER_VERSION == CANONICAL_PARSER_VERSION
    assert PARSER_VERSION != "2.2.0_clean_segments"


@pytest.mark.unit
def test_harness_guard_quarantines_duplicate_run(tmp_path: Path) -> None:
    """Harness must detect duplicate per-question records (including latencies) and quarantine."""
    results_dir = tmp_path / "results"
    results_dir.mkdir(parents=True)

    # 1. Existing baseline run
    baseline_records = [
        {
            "question_id": "q1",
            "contract_id": "c1",
            "question": "What are payment terms?",
            "answer": "Net 30 [3.0]",
            "latency_ms": 1245.5,
            "tokens": 42,
            "citation_valid": True,
        },
        {
            "question_id": "q2",
            "contract_id": "c1",
            "question": "What is governing law?",
            "answer": "Delaware [6.0]",
            "latency_ms": 980.2,
            "tokens": 28,
            "citation_valid": True,
        },
    ]

    baseline_file = results_dir / "eval_answers_20261114_133219.json"
    baseline_data = {
        "date": "2026-11-14T13:32:19Z",
        "provider": "openai_compat",
        "model": "openai/gpt-oss-120b",
        "per_question_results": baseline_records,
    }
    baseline_file.write_text(json.dumps(baseline_data), encoding="utf-8")

    # 2. Check identical records against baseline
    is_dup, dup_name = check_duplicate_results(baseline_records, results_dir, current_stem="eval_answers_20261125_042125")
    assert is_dup is True
    assert dup_name == "eval_answers_20261114_133219.json"

    # 3. Check modified latency or answers (not a duplicate)
    fresh_records = [
        {
            "question_id": "q1",
            "contract_id": "c1",
            "question": "What are payment terms?",
            "answer": "Net 30 [3.0]",
            "latency_ms": 1310.8,  # different latency
            "tokens": 42,
            "citation_valid": True,
        },
        {
            "question_id": "q2",
            "contract_id": "c1",
            "question": "What is governing law?",
            "answer": "Delaware [6.0]",
            "latency_ms": 980.2,
            "tokens": 28,
            "citation_valid": True,
        },
    ]
    is_dup_fresh, dup_fresh_name = check_duplicate_results(fresh_records, results_dir, current_stem="eval_answers_fresh")
    assert is_dup_fresh is False
    assert dup_fresh_name is None


@pytest.mark.unit
def test_git_dirty_metadata_and_refusal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Working tree dirty check returns bool and refuses to write unless allow_dirty is set."""
    dirty_val = is_git_dirty()
    assert isinstance(dirty_val, bool)

    from clauseguard.ask import eval_answers

    monkeypatch.setattr(eval_answers, "RESULTS_DIR", tmp_path)

    # When dirty and allow_dirty is False, run_answer_eval refuses
    monkeypatch.setattr(eval_answers, "is_git_dirty", lambda: True)
    res = eval_answers.run_answer_eval(retrieval_only=True, allow_dirty=False)
    assert res == {}

    # When dirty and allow_dirty is True, run_answer_eval records git_dirty and allow_dirty
    # (mocking DB pre-flight / question loop to verify metadata structure)
    monkeypatch.setattr(eval_answers, "setup_evaluation_contracts", lambda s: {})
    monkeypatch.setattr(eval_answers, "check_eval_contracts_preflight", lambda s, m: None)
    monkeypatch.setattr(eval_answers, "build_questions_list", lambda: [])
    monkeypatch.setattr(eval_answers, "check_duplicate_results", lambda r, d, s: (False, None))

    res_allowed = eval_answers.run_answer_eval(retrieval_only=True, allow_dirty=True)
    assert res_allowed.get("git_dirty") is True
    assert res_allowed.get("allow_dirty") is True
