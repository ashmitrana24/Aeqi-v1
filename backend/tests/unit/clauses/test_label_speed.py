"""Clause labelling is batched and searches each pattern once; the labels must not change."""

from __future__ import annotations

import re
from types import SimpleNamespace

import pytest

from clauseguard.clauses import model
from clauseguard.clauses.model import ClauseClassifier, classify_clause, label_clauses
from clauseguard.clauses.rules import _RULES, classify_clause_rules

_LONG = "General operational provisions and background clauses. " * 60
CLAUSES = [
    ("This Agreement shall be governed by the laws of Delaware.", "Governing Law"),
    ("", "Force Majeure"),
    ("", ""),
    (_LONG + "Either party shall maintain in strict confidence all Confidential Information. " + _LONG, "Covenants"),
    ("The Supplier shall\nindemnify  and\thold\n\nharmless the Customer.", ""),
    ("The fee is payable within 30 days.", "Fees"),
]


# What would break "a match in the raw text is also a match in the collapsed text":
# anchors, look-around, a literal newline or tab, two spaces in a row, or \s at either end.
_UNSAFE = re.compile(r"\\[AZntr]|\(\?[=!<]|(?<!\[)\^|\$(?!\?)|  |^\\s|\\s[+*?]?$")


def test_rule_patterns_allow_a_single_search() -> None:
    patterns = [p for r in _RULES for p in (*r.patterns, *r.negative_patterns)]
    assert len(patterns) > 100
    without_negated_sets = {p.pattern: re.sub(r"\[\^[^\]]*\]", "X", p.pattern) for p in patterns}
    assert [p for p, bare in without_negated_sets.items() if _UNSAFE.search(bare.replace(r"\$", ""))] == []


@pytest.mark.parametrize("bad", [r"^fee", r"fee$", r"(?<!no )fee", r"fee\nschedule", r"fee\s+", r"\s+fee"])
def test_the_pattern_check_notices_unsafe_patterns(bad: str) -> None:
    assert _UNSAFE.search(bad)


def test_rules_match_across_line_breaks() -> None:
    labels = {m["label"] for m in classify_clause_rules(CLAUSES[4][0])}
    assert "indemnification" in labels


@pytest.mark.parametrize("with_model", [True, False])
def test_batch_gives_the_same_labels_as_one_at_a_time(with_model: bool, tmp_path) -> None:
    clf = ClauseClassifier() if with_model else ClauseClassifier(model_dir=tmp_path)
    assert clf.is_model_loaded is with_model
    batch = clf.classify_clauses(CLAUSES)
    assert batch == [clf.classify_clause(t, heading=h) for t, h in CLAUSES]
    assert batch[2] == []
    assert "confidentiality" in {p["label"] for p in batch[3]}


def test_label_clauses_crosses_batches_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(model, "_BATCH_CLAUSES", 4)
    clauses = [SimpleNamespace(text=t, heading=h) for t, h in CLAUSES]
    assert label_clauses(clauses) == [classify_clause(t, heading=h) for t, h in CLAUSES]


def test_label_clauses_stops_when_time_runs_out(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(model, "_BATCH_CLAUSES", 2)
    ticks = iter([0.0, 1.0, 11.0])
    monkeypatch.setattr(model.time, "perf_counter", lambda: next(ticks))
    clauses = [SimpleNamespace(text=t, heading=h) for t, h in CLAUSES]
    assert len(label_clauses(clauses, budget_seconds=10.0)) == 2
