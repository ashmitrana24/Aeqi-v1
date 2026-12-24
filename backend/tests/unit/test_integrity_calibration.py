"""The calibration maths: counting rules, unknown rates and the threshold choice."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "eval"))

import integrity_calibration as cal


def _doc(doc_id: str, tampers: list[str] | None = None, source: str = "cuad", findings: list[tuple] = ()) -> dict:
    return {
        "doc_id": doc_id,
        "source_type": source,
        "tamper_types": tampers or [],
        "findings": [
            {"type": t, "module": "consistency", "severity": sev, "details": {"uncertain": unc}}
            for t, sev, unc in findings
        ],
        "error": None,
    }


@pytest.mark.unit
def test_rate_with_no_documents_is_unknown_not_zero() -> None:
    assert cal.rate(0, 0)["rate"] is None


@pytest.mark.unit
def test_wilson_interval_matches_published_value() -> None:
    # 15/52 deleted clauses
    r = cal.rate(15, 52)
    assert r["rate"] == 0.2885
    assert r["ci95"] == pytest.approx([0.1833, 0.4230], abs=0.001)


@pytest.mark.unit
def test_low_and_uncertain_findings_are_not_false_alarms() -> None:
    docs = [
        _doc("a", findings=[("dangling_reference", "low", False)]),
        _doc("b", findings=[("dangling_reference", "medium", True)]),
        _doc("c", findings=[("dangling_reference", "medium", False)]),
    ]
    got = cal.detector_reliability(docs)["false_alarms_by_type"]["dangling_reference"]["clean_cuad"]
    assert (got["hits"], got["total"]) == (1, 3)


@pytest.mark.unit
def test_recall_counts_only_the_expected_type() -> None:
    docs = [
        _doc("a", ["party_swap"], findings=[("party_name_variant", "medium", False)]),
        _doc("b", ["party_swap"], findings=[("numbering_gap", "medium", False)]),
    ]
    got = cal.detector_reliability(docs)["recall_by_tamper"]["party_swap"]["scored"]
    assert (got["hits"], got["total"]) == (1, 2)


@pytest.mark.unit
def test_threshold_moves_a_single_medium_finding_between_bands() -> None:
    docs = [_doc("a", findings=[("dangling_reference", "medium", False)])]
    assert cal.band_rates(docs, 8)["clean_cuad"]["hits"] == 1
    assert cal.band_rates(docs, 10)["clean_cuad"]["hits"] == 0


def _sweep(cuad: float, recall: float) -> dict:
    return {"clean_cuad": {"rate": cuad}, **{t: {"rate": recall} for t in cal.THRESHOLD_TAMPERS}}


@pytest.mark.unit
def test_threshold_choice_never_buys_quiet_with_missed_tampering() -> None:
    assert cal.choose_threshold({8: _sweep(0.10, 0.95), 10: _sweep(0.02, 0.40)}) == 8
    assert cal.choose_threshold({1: _sweep(0.10, 0.95), 8: _sweep(0.10, 0.95)}) == 1
    assert cal.choose_threshold({8: _sweep(0.30, 0.95)}) is None
