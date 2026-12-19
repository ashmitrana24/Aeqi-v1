"""eval/consistency_eval.py must score localization per document, not share one map."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

_EVAL_DIR = Path(__file__).resolve().parents[3] / "eval"
if str(_EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(_EVAL_DIR))

import consistency_eval  # noqa: E402

from clauseguard.schemas.findings import Finding, Severity  # noqa: E402


def _finding(clause_ref: str) -> Finding:
    return Finding(
        module="consistency", type="party_name_variant", severity=Severity.MEDIUM,
        page=1, clause_ref=clause_ref, evidence="e", explanation="x",
    )


@pytest.mark.unit
def test_localization_is_scored_per_document(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # doc a: finding in the labelled clause 5. doc b: finding in clause 9, label says 3.
    refs = {b"a": "5", b"b": "9"}
    for name in refs:
        (tmp_path / f"{name.decode()}.pdf").write_bytes(name)
    monkeypatch.setattr(consistency_eval, "parse_document", lambda data: data)
    monkeypatch.setattr(
        consistency_eval, "analyze",
        lambda data, settings: SimpleNamespace(findings=[_finding(refs[data])]),
    )

    def item(doc_id: str, clause: str) -> dict:
        return {
            "doc_id": doc_id, "is_tampered": True, "tamper_types": ["party_swap"],
            "tamper_details": [{"tamper_type": "party_swap", "clause_id": clause, "page": None}],
        }

    res = consistency_eval.evaluate_split("t", [item("a", "5"), item("b", "3")], tmp_path)
    stats = res["recall_per_type"]["party_swap"]
    assert stats["flagged"] == 2
    assert stats["localized"] == 1
    assert stats["page_localized"] == 2
