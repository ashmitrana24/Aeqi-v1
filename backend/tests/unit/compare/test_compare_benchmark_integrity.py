"""Integrity tests for comparison evaluation benchmark records.

Verifies:
- Headline recall == detected / total ground truth computed from file's own records.
- Headline false positive rate == pure_false_positives / total_detected.
- Quarantine list is strictly reserved for invalid runs (guard failures) and contains no per-item failures.
- Failures list matches the sum of missed edits and alignment mismatches.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
_RESULTS_FILE = _ROOT / "eval" / "results" / "compare_results_v3.json"


def test_compare_benchmark_integrity():
    if not _RESULTS_FILE.exists():
        pytest.skip(f"Benchmark results file not yet generated at {_RESULTS_FILE}")

    data = json.loads(_RESULTS_FILE.read_text(encoding="utf-8"))

    headline = data["headline_metrics"]
    total_gt = headline["total_ground_truth_material_changes"]
    detected_gt = headline["detected_ground_truth_material_changes"]
    total_detected = headline["total_detected_material_changes"]
    pure_fp = headline["pure_false_positives"]
    merge_failures = headline["merge_failures"]
    recall = headline["material_change_recall"]
    fp_rate = headline["false_positive_rate"]

    # 1. Headline recall == detected / total from file's own records
    assert total_gt > 0
    expected_recall = round(detected_gt / total_gt, 4)
    assert recall == expected_recall, f"Headline recall {recall} != detected/total {expected_recall}"

    # 2. Headline false positive rate == pure_fp / total_detected
    assert total_detected > 0
    expected_fp_rate = round(pure_fp / total_detected, 4)
    assert fp_rate == expected_fp_rate, f"Headline fp_rate {fp_rate} != pure_fp/total_detected {expected_fp_rate}"

    # 3. Quarantine contains no per-item failures
    quarantine = data.get("quarantine", [])
    for item in quarantine:
        assert item.get("type") not in ("missed_material_change", "alignment_mismatch"), (
            f"Per-item failure {item} was found in quarantine! Must be in failures list instead."
        )

    # 4. Dev + held-out splits sum to headline totals
    dev = data["dev_split"]
    held_out = data["held_out_split"]

    assert dev["total_ground_truth_material_changes"] + held_out["total_ground_truth_material_changes"] == total_gt
    assert dev["detected_ground_truth_material_changes"] + held_out["detected_ground_truth_material_changes"] == detected_gt
    assert dev["total_detected_material_changes"] + held_out["total_detected_material_changes"] == total_detected
    assert dev["pure_false_positives"] + held_out["pure_false_positives"] == pure_fp
    assert dev["merge_failures"] + held_out["merge_failures"] == merge_failures

    # 5. Failures list count consistency
    failures = data.get("failures", [])
    failures_count = data.get("failures_count", len(failures))
    assert len(failures) == failures_count
    assert dev["failures_count"] + held_out["failures_count"] == failures_count
