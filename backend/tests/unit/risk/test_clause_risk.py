"""Clause risk rules: what they flag, what they must leave alone, and how they score."""

from __future__ import annotations

import pytest

from clauseguard.risk.clause_risk import RULES, ClauseText, assess_clause_risk

GOOD = {r.name: {"precision": 0.9, "hits": 50} for r in RULES}
CAP = "In no event shall either party's total liability exceed the fees paid under this Agreement."


def names(*texts: str, **kwargs) -> set[str]:
    clauses = [ClauseText(str(i), t) for i, t in enumerate(texts, 1)]
    return {i.rule for i in assess_clause_risk(clauses, reliability=GOOD, **kwargs).items}


@pytest.mark.parametrize(("rule", "text"), [
    ("one_sided_termination", "Customer may terminate this Agreement for convenience upon thirty (30) days written notice."),
    ("one_sided_termination", "This Agreement may be terminated by Acme at any time upon written notice to Supplier."),
    ("one_sided_indemnity", "Supplier shall defend, indemnify and hold harmless Customer from all claims."),
    ("auto_renewal", "This Agreement shall automatically renew for successive one-year periods."),
    ("broad_non_compete", "Consultant shall not compete with the Company anywhere in the world."),
    ("broad_non_compete", "For a period of three (3) years after termination of this Agreement, Agent shall not engage in any competing business."),
    ("unilateral_amendment", "Provider may modify the terms of this Agreement at any time in its sole discretion."),
    ("liability_outside_cap", "Except for breach of Section 9, in no event shall either party be liable for indirect damages."),
])
def test_flags_risky_wording(rule: str, text: str) -> None:
    assert rule in names(text)


@pytest.mark.parametrize(("rule", "texts"), [
    ("one_sided_termination", ["Either party may terminate this Agreement for convenience upon 30 days notice."]),
    ("one_sided_termination", ["Customer may terminate this Agreement at any time upon 30 days notice.",
                               "This Agreement may be terminated by Supplier at any time upon 60 days notice."]),
    ("one_sided_termination", ["Customer may terminate this Agreement at any time if Supplier becomes insolvent."]),
    ("one_sided_termination", ["In the event of a delay, Customer may terminate this Agreement at any time."]),
    ("one_sided_indemnity", ["Each party shall indemnify the other party from third party claims."]),
    ("one_sided_indemnity", ["Supplier shall indemnify Customer from claims.", "Customer shall indemnify Supplier from claims."]),
    ("one_sided_indemnity", ["The Indemnifying Party shall indemnify the other from claims."]),
    ("auto_renewal", ["This Agreement may be renewed for one year by written agreement."]),
    ("auto_renewal", ["The term shall not be automatically extended."]),
    ("broad_non_compete", ["Consultant shall not compete with the Company in Ohio for six months after termination."]),
    ("unilateral_amendment", ["This Agreement may be amended only by a written agreement signed by both parties."]),
    ("unilateral_amendment", ["Provider may not modify the terms of this Agreement at any time."]),
    ("no_liability_cap", [CAP]),
    ("liability_outside_cap", [CAP]),
])
def test_leaves_balanced_wording_alone(rule: str, texts: list[str]) -> None:
    assert rule not in names(*texts)


def test_no_cap_found_has_no_invented_source() -> None:
    item = assess_clause_risk([ClauseText("1", "Fees are due in 30 days.")], reliability=GOOD).items[0]
    assert item.rule == "no_liability_cap"
    assert item.sources == []


def test_rule_below_the_bar_is_possible_and_never_scores() -> None:
    clauses = [ClauseText("1", CAP), ClauseText("2", "Supplier shall indemnify Customer from claims.")]
    for measured in ({}, {"one_sided_indemnity": {"precision": 0.79, "hits": 90}}, {"one_sided_indemnity": {"precision": 1.0, "hits": 3}}):
        summary = assess_clause_risk(clauses, reliability=measured)
        assert [(i.rule, i.status) for i in summary.items] == [("one_sided_indemnity", "possible")]
        assert (summary.score, summary.band) == (0, "low")
        assert "check manually" in summary.headline


def test_measured_rule_scores_and_links_to_its_clause() -> None:
    clauses = [ClauseText("1", CAP), ClauseText("7.2", "Supplier shall indemnify Customer from claims.", page=4)]
    summary = assess_clause_risk(clauses, reliability=GOOD)
    item = summary.items[0]
    assert (item.status, item.party, summary.score, summary.band) == ("flagged", "Supplier", 30, "medium")
    assert (item.sources[0].clause_id, item.sources[0].page) == ("7.2", 4)


def test_rules_that_rely_on_missing_wording_need_reliable_segmentation() -> None:
    text = "Customer may terminate this Agreement for convenience."
    summary = assess_clause_risk([ClauseText("1", text)], segmentation_unreliable=True, reliability=GOOD)
    assert summary.items == []
    assert summary.checks_skipped["no_liability_cap"] == "clause_boundaries_unreliable"
    assert "one_sided_termination" in summary.checks_skipped


@pytest.mark.parametrize("kwargs", [{"clauses": []}, {"clauses": [ClauseText("1", "x")], "needs_ocr": True}])
def test_unreadable_contract_is_not_scored_as_low_risk(kwargs) -> None:
    clauses = kwargs.pop("clauses")
    summary = assess_clause_risk(clauses, **kwargs)
    assert (summary.status, summary.score, summary.band) == ("not_assessed", None, None)


def test_clean_result_does_not_claim_the_contract_is_safe() -> None:
    summary = assess_clause_risk([ClauseText("1", CAP)], reliability=GOOD)
    assert summary.items == []
    assert "does not mean the contract is safe" in summary.headline


def test_long_clause_finishes_quickly() -> None:
    import time
    text = "Supplier Shall Not And May " * 8000
    start = time.perf_counter()
    assess_clause_risk([ClauseText("1", text)])
    assert time.perf_counter() - start < 5


def test_party_name_is_shown_as_written_and_quote_contains_the_match() -> None:
    text = "EMV Liability EMV shall " + "protect " * 5 + "and indemnify Manufacturer " + "from any claim " * 60
    item = next(i for i in assess_clause_risk([ClauseText("1", text)], reliability=GOOD).items if i.rule == "one_sided_indemnity")
    assert item.party == "EMV"
    assert "indemnify" in item.sources[0].evidence
    assert len(item.sources[0].evidence) <= 400
