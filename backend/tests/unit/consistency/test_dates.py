"""Unit tests for date parser and date consistency detectors."""

import datetime

import pytest

from clauseguard.consistency.dates import detect_dates, parse_date
from clauseguard.consistency.models import ConsistencySettings
from clauseguard.consistency.text_index import build_text_index
from clauseguard.schemas.findings import Severity
from clauseguard.schemas.parsed import ClauseModel, PageModel, ParsedDocument

pytestmark = pytest.mark.unit


def _make_doc(text: str, clause_id: str = "2.1") -> ParsedDocument:
    return ParsedDocument(
        page_count=1,
        pages=[PageModel(page_no=1, width=612.0, height=792.0, text=text, char_count=len(text))],
        clauses=[
            ClauseModel(
                order_idx=0,
                clause_id=clause_id,
                heading="Term and Termination",
                text=text,
                level=1,
                page_start=1,
                page_end=1,
                kind="clause",
            )
        ],
    )


def test_parse_date_formats():
    # 1. ISO
    d1 = parse_date("2026-01-01")
    assert d1.date == datetime.date(2026, 1, 1)
    assert d1.is_ambiguous is False

    # 2. Ordinal day of month
    d2 = parse_date("1st day of January, 2026")
    assert d2.date == datetime.date(2026, 1, 1)

    # 3. Month day, year
    d3 = parse_date("January 1, 2026")
    assert d3.date == datetime.date(2026, 1, 1)

    # 4. Day Month Year
    d4 = parse_date("1 Jan 2026")
    assert d4.date == datetime.date(2026, 1, 1)

    # 5. Numeric DMY
    d5 = parse_date("01/01/2026", "DMY")
    assert d5.date == datetime.date(2026, 1, 1)
    assert d5.is_ambiguous is False

    # 6. Numeric dotted
    d6 = parse_date("01.01.2026", "DMY")
    assert d6.date == datetime.date(2026, 1, 1)


def test_parse_date_rejects_impossible_dates():
    assert parse_date("31 February 2026") is None
    assert parse_date("2026-02-30") is None
    assert parse_date("32/01/2026") is None
    assert parse_date("not a date") is None
    assert parse_date("") is None
    assert parse_date(None) is None


def test_ambiguous_numeric_date_flag():
    d_amb = parse_date("05/06/2026", "DMY")
    assert d_amb.date == datetime.date(2026, 6, 5)
    assert d_amb.is_ambiguous is True

    d_unamb = parse_date("15/06/2026", "DMY")
    assert d_unamb.is_ambiguous is False


def test_end_before_start_date_flagged_high():
    text = (
        "This Agreement is effective as of 2024-06-01 and shall terminate on 2023-01-15 "
        "unless extended by mutual written agreement."
    )
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, stats = detect_dates(index, ConsistencySettings())
    assert len(findings) == 1
    f = findings[0]
    assert f.type == "date_order_conflict"
    assert f.severity == Severity.HIGH
    assert "2023-01-15" in f.evidence
    assert stats["date_order_conflicts"] == 1


def test_ambiguous_numeric_end_before_start_reduces_severity_to_medium():
    text = (
        "This Agreement is effective from 2024-06-01 and expires on 05/04/2024."
    )  # 05/04/2024 DMY is 5 April 2024 (before 1 June 2024), ambiguous
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, _stats = detect_dates(index, ConsistencySettings())
    assert len(findings) == 1
    f = findings[0]
    assert f.type == "date_order_conflict"
    assert f.severity == Severity.MEDIUM
    assert "ambiguous" in f.explanation.lower()


def test_conflicting_effective_date_definitions_flagged_medium():
    text = (
        "'Effective Date' means 2024-01-01. The 'Effective Date' is 2024-06-01 for all operational provisions."
    )
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, stats = detect_dates(index, ConsistencySettings())
    assert any(f.type == "effective_date_conflict" for f in findings)
    f = next(f for f in findings if f.type == "effective_date_conflict")
    assert f.severity == Severity.MEDIUM
    assert stats["effective_date_conflicts"] == 1


def test_term_length_mismatch_flagged_medium():
    text = (
        "This Agreement is effective on 2024-01-01 and terminates on 2026-01-01, "
        "for a period of 5 years unless terminated earlier."
    )  # 2 years span between 2024 and 2026, but states 5 years
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, stats = detect_dates(index, ConsistencySettings())
    assert any(f.type == "term_length_conflict" for f in findings)
    f = next(f for f in findings if f.type == "term_length_conflict")
    assert f.severity == Severity.MEDIUM
    assert stats["term_conflicts"] == 1


def test_matching_term_length_not_flagged():
    text = (
        "This Agreement is effective on 2024-01-01 and terminates on 2025-01-01, "
        "for a period of 1 year unless terminated earlier."
    )
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, _stats = detect_dates(index, ConsistencySettings())
    term_findings = [f for f in findings if f.type == "term_length_conflict"]
    assert len(term_findings) == 0


def test_different_events_with_different_dates_not_flagged():
    text = (
        "Party A was incorporated on 2015-03-12. Party B signed the MoU on 2021-08-10. "
        "The first milestone review occurred on 2022-11-05."
    )
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, _stats = detect_dates(index, ConsistencySettings())
    assert len(findings) == 0


def test_milestone_date_sequence_out_of_order_flagged():
    """Milestone 2 due earlier than Milestone 1 is flagged as date_order_conflict."""
    text = (
        "The project shall be delivered in two milestones. "
        "Milestone 1 shall be delivered by 30th July, 2025. "
        "Milestone 2 shall be delivered by 10th June, 2025."
    )
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, _stats = detect_dates(index, ConsistencySettings())
    ms_conflicts = [f for f in findings if f.type == "date_order_conflict" and f.details.get("rule_id") == "CONSISTENCY_MILESTONE_DATE_ORDER_CONFLICT"]
    assert len(ms_conflicts) == 1
    f = ms_conflicts[0]
    assert f.severity == Severity.HIGH
    assert "Milestone 2" in f.explanation
    assert "Milestone 1" in f.explanation
    assert "10th June, 2025" in f.explanation
    assert "30th July, 2025" in f.explanation


def test_milestone_date_sequence_in_order_no_finding():
    """Milestones in chronological order produce zero findings."""
    text = (
        "The project shall be delivered in two milestones. "
        "Milestone 1 shall be delivered by 10th June, 2025. "
        "Milestone 2 shall be delivered by 30th July, 2025."
    )
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, _stats = detect_dates(index, ConsistencySettings())
    ms_conflicts = [f for f in findings if f.type == "date_order_conflict" and f.details.get("rule_id") == "CONSISTENCY_MILESTONE_DATE_ORDER_CONFLICT"]
    assert len(ms_conflicts) == 0


def test_retroactive_effective_date_earlier_than_signing_not_flagged():
    """Regression test: an effective date earlier than signing date is normal (retroactive) and not a conflict."""
    text = (
        "This Agreement is entered into on October 15, 2026, effective as of October 1, 2026. "
        "The Agreement terminates on October 12, 2026."
    )
    doc = _make_doc(text)
    index = build_text_index(doc)
    findings, stats = detect_dates(index, ConsistencySettings())

    # Effective date (Oct 1) is operative start; termination (Oct 12) is after effective date.
    # Retroactive start before signing date is not an order conflict.
    assert len(findings) == 0
    assert stats["date_order_conflicts"] == 0



def _types(text: str) -> list[str]:
    findings, _stats = detect_dates(build_text_index(_make_doc(text)), ConsistencySettings())
    return [f.type for f in findings]


@pytest.mark.parametrize("start", [
    "This Agreement commences on 1 April 2026",
    "This Agreement shall commence on 1 April 2026",
    "The term of this Lease begins on 1 April 2026",
    "This Contract takes effect from 1 April 2026",
    "This Licence shall come into force on 1 April 2026",
])
def test_contract_that_ends_before_it_starts_is_found(start: str):
    signed = "This Agreement is made on 1 March 2026 between Alpha Limited and Beta Limited. "
    assert _types(f"{signed}{start} and expires on 31 March 2026.") == ["date_order_conflict"]
    assert _types(f"{signed}{start} and expires on 31 March 2027.") == []


def test_commencing_and_ending_pair_is_compared_only_with_itself():
    assert _types("The services run commencing on 1 April 2026 and ending on 31 March 2026.") == ["date_order_conflict"]
    # A contract year that ends early in a longer contract is normal.
    assert _types(
        "This Agreement is effective as of 1 January 2026. "
        "The last year of the earlier plan is the period commencing on 1 January 2025 and ending on 31 December 2025."
    ) == []


@pytest.mark.parametrize("text", [
    "WHEREAS, the previous agreement expired on 28 May 2025.",
    "The earlier contracts are terminated on 30 April 2025.",
    "The first renewal term shall commence on 1 April 2028.",
    "The rent commences on 1 June 2028.",
])
def test_dates_of_other_events_are_not_the_contract_term(text: str):
    assert _types(f"This Agreement is effective as of 1 April 2026 and expires on 31 March 2027. {text}") == []


@pytest.mark.parametrize("duty", [
    "The Supplier shall not compete with the Client for a period of two (2) years after this Agreement ends.",
    "During the Term of this Agreement and for a period of one year thereafter, neither party shall solicit staff.",
    "The Warrants shall be exercisable for a period of three (3) years from their date of issue.",
    "Company warrants all Products to be free from defects for a period of ninety (90) days from delivery.",
    "Each party shall keep the terms of this Agreement confidential for a period of five years.",
    "This Agreement may be renewed for a further period of three years.",
])
def test_period_of_another_duty_is_not_the_contract_length(duty: str):
    assert _types(f"This Agreement is effective as of 1 April 2026 and expires on 31 March 2027. {duty}") == []


@pytest.mark.parametrize("length", [
    "This Agreement shall remain in force for a period of three years.",
    "The term of this Agreement is for a period of three (3) years.",
    "This Lease shall be valid for a term of 36 months.",
])
def test_wrong_contract_length_is_still_found(length: str):
    dates = "This Agreement is effective as of 1 April 2026 and expires on 31 March 2027. "
    assert _types(dates + length) == ["term_length_conflict"]
