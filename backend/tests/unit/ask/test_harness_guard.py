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
)


@pytest.mark.unit
def test_harness_metadata_helpers() -> None:
    """Verify metadata generation helpers return valid values."""
    commit = get_git_commit_hash()
    assert isinstance(commit, str) and len(commit) > 0

    p_hash = get_system_prompt_hash()
    assert isinstance(p_hash, str) and len(p_hash) == 64

    assert PARSER_VERSION == "2.2.0_clean_segments"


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
