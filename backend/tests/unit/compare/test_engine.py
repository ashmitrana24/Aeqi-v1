"""Unit tests for Module 7 Compare diff engine, alignment, and materiality."""

from __future__ import annotations

import json
import pathlib

from clauseguard.compare import (
    ClauseData,
    compare_documents,
    compute_findings_delta,
)
from clauseguard.compare.materiality import classify_diff_chunk
from clauseguard.parsing.parse_document import parse_document

FIXTURES_DIR = pathlib.Path(__file__).resolve().parents[2] / "fixtures" / "compare"


def test_formatting_only_zero_changes() -> None:
    """Pure formatting differences must produce ZERO changes."""
    text_a = (
        "This Agreement is made on 1st\u00a0April,\u202f2025 by and between “The Client” "
        "and “The Service\u2011Provider”. The par-\nties agree to the terms below."
    )
    text_b = (
        "this agreement is made on 1st April, 2025 by and between \"The Client\" "
        "and \"The Service-Provider\". The parties agree to the terms below."
    )

    clauses_a = [ClauseData(order_idx=0, clause_id="1", heading="Preamble", text=text_a)]
    clauses_b = [ClauseData(order_idx=0, clause_id="1", heading="Preamble", text=text_b)]

    result = compare_documents(clauses_a, clauses_b)

    assert result["counts"]["unchanged"] == 1
    assert result["counts"]["modified"] == 0
    assert result["counts"]["material_changes"] == 0
    assert len(result["material_changes"]) == 0
    assert result["aligned_clauses"][0]["status"] == "unchanged"
    assert len(result["aligned_clauses"][0]["diff_segments"]) == 1
    assert result["aligned_clauses"][0]["diff_segments"][0]["op"] == "equal"


def test_alignment_survives_renumbering() -> None:
    """Clause alignment must survive renumbering when a clause is inserted at the top."""
    clauses_a = [
        ClauseData(order_idx=0, clause_id="1", heading="Scope", text="The service provider shall design and build the system."),
        ClauseData(order_idx=1, clause_id="2", heading="Term", text="This agreement shall continue for two years."),
        ClauseData(order_idx=2, clause_id="3", heading="Payment", text="The total fee payable is Rs. 10,00,000."),
    ]
    clauses_b = [
        ClauseData(order_idx=0, clause_id="1", heading="Definitions", text="Definitions used in this agreement include deliverables and fees."),
        ClauseData(order_idx=1, clause_id="2", heading="Scope", text="The service provider shall design and build the system."),
        ClauseData(order_idx=2, clause_id="3", heading="Term", text="This agreement shall continue for two years."),
        ClauseData(order_idx=3, clause_id="4", heading="Payment", text="The total fee payable is Rs. 10,00,000."),
    ]

    result = compare_documents(clauses_a, clauses_b)

    counts = result["counts"]
    assert counts["added"] == 1
    assert counts["unchanged"] == 3
    assert counts["moved"] == 3  # All three old clauses had their clause_id changed
    assert counts["removed"] == 0


def test_alignment_retitled_and_moved() -> None:
    """Detects retitled and relative order moved clauses."""
    clauses_a = [
        ClauseData(order_idx=0, clause_id="1", heading="Old Title", text="Content of the first clause."),
        ClauseData(order_idx=1, clause_id="2", heading="Second", text="Content of the second clause."),
    ]
    # In B, heading is changed and order is inverted
    clauses_b = [
        ClauseData(order_idx=0, clause_id="2", heading="Second", text="Content of the second clause."),
        ClauseData(order_idx=1, clause_id="1", heading="New Title", text="Content of the first clause."),
    ]

    result = compare_documents(clauses_a, clauses_b)

    pair_1 = next(p for p in result["aligned_clauses"] if p["clause_a_id"] == "1")
    assert pair_1["retitled"] is True
    assert pair_1["moved"] is True


def test_material_change_kinds() -> None:
    """Verify classification of each material kind."""
    # 1. amount
    assert classify_diff_chunk("Rs. 18,50,000", "Rs. 15,00,000") == "amount"
    assert classify_diff_chunk("Rupees Eighteen Lakh", "Rupees Fifteen Lakh") == "amount"
    assert classify_diff_chunk("$100,000", "$50,000") == "amount"

    # 2. percentage
    assert classify_diff_chunk("twelve per cent (12%)", "eighteen per cent (18%)") == "percentage"
    assert classify_diff_chunk("12%", "18%") == "percentage"

    # 3. duration_or_number
    assert classify_diff_chunk("thirty (30)", "fifteen (15)", "paid within days of") == "duration_or_number"
    assert classify_diff_chunk("twelve (12)", "twenty-four (24)", "for months after") == "duration_or_number"
    assert classify_diff_chunk("two (2) days after", "on the date of", "deemed received dispatch") == "duration_or_number"

    # 4. date
    assert classify_diff_chunk("10th June, 2025", "30th July, 2025") == "date"
    assert classify_diff_chunk("31st March, 2024", "19th April, 2027") == "date"

    # 5. party_or_defined_term
    assert classify_diff_chunk("Either Party", "The Client") == "party_or_defined_term"
    assert classify_diff_chunk("Vertex Ledgers Technologies Private Limited", "The Client") == "party_or_defined_term"

    # 6. modal_or_negation
    assert classify_diff_chunk("shall", "may") == "modal_or_negation"
    assert classify_diff_chunk("shall not", "shall") == "modal_or_negation"
    assert classify_diff_chunk("will", "will not") == "modal_or_negation"

    # 7. qualifier_removed_or_added
    assert classify_diff_chunk("or payable", "") == "qualifier_removed_or_added"
    assert classify_diff_chunk("direct, indirect or consequential", "") == "qualifier_removed_or_added"

    # 8. legal_reference
    assert classify_diff_chunk("1940", "1996", "Conciliation Act, by a sole") == "legal_reference"
    assert classify_diff_chunk("Section 138", "Section 141") == "legal_reference"
    assert classify_diff_chunk("interim relief", "arbitral award") == "legal_reference"

    # 9. other (non-material)
    assert classify_diff_chunk("rapidly", "promptly") == "other"


def test_findings_delta() -> None:
    """Findings delta: resolved, new, and unchanged."""
    findings_a = [
        {"type": "contradiction", "severity": "high", "clause_ref": "4", "explanation": "Contradiction in fees"},
        {"type": "missing_clause", "severity": "medium", "clause_ref": "18", "explanation": "Missing stamp duty"},
    ]
    findings_b = [
        {"type": "contradiction", "severity": "high", "clause_ref": "4", "explanation": "Contradiction in fees"},
        {"type": "unilateral_termination", "severity": "high", "clause_ref": "12", "explanation": "One-sided termination"},
    ]
    clause_map = {"4": "4", "18": "18", "12": "12"}

    delta = compute_findings_delta(findings_a, findings_b, clause_map)

    assert len(delta.unchanged) == 1
    assert delta.unchanged[0]["type"] == "contradiction"
    assert len(delta.resolved) == 1
    assert delta.resolved[0]["type"] == "missing_clause"
    assert len(delta.new) == 1
    assert delta.new[0]["type"] == "unilateral_termination"


def test_determinism() -> None:
    """compare_documents must return byte-identical JSON for identical inputs."""
    clauses_a = [
        ClauseData(order_idx=0, clause_id="1", heading="Term", text="Term is thirty (30) days."),
        ClauseData(order_idx=1, clause_id="2", heading="Payment", text="Fees are Rs. 10,000."),
    ]
    clauses_b = [
        ClauseData(order_idx=0, clause_id="1", heading="Term", text="Term is fifteen (15) days."),
        ClauseData(order_idx=1, clause_id="2", heading="Payment", text="Fees are Rs. 12,000."),
    ]

    res1 = compare_documents(clauses_a, clauses_b)
    res2 = compare_documents(clauses_a, clauses_b)

    dump1 = json.dumps(res1, sort_keys=True)
    dump2 = json.dumps(res2, sort_keys=True)

    assert dump1 == dump2


def test_too_different_threshold() -> None:
    """Flags too_different=True when fewer than 20 percent of clauses align."""
    # 10 completely disparate clauses in A and B
    clauses_a = [
        ClauseData(order_idx=i, clause_id=str(i), heading=f"Alpha {i}", text=f"Completely different text alpha {i} lorem ipsum.")
        for i in range(10)
    ]
    clauses_b = [
        ClauseData(order_idx=i, clause_id=f"B_{i}", heading=f"Beta {i}", text=f"Zeta omega unrelated content beta {i} dolor sit amet.")
        for i in range(10)
    ]

    res = compare_documents(clauses_a, clauses_b)
    assert res["too_different"] is True


def test_fixture_clean_vs_clean_v2() -> None:
    """clean vs clean_v2: EXACTLY six material changes and zero false positives."""
    clean_p = FIXTURES_DIR / "software_services_agreement_india_clean.pdf"
    clean_v2_p = FIXTURES_DIR / "software_services_agreement_india_clean_v2.pdf"

    assert clean_p.exists(), f"Fixture missing: {clean_p}"
    assert clean_v2_p.exists(), f"Fixture missing: {clean_v2_p}"

    doc_clean = parse_document(clean_p.read_bytes())
    doc_v2 = parse_document(clean_v2_p.read_bytes())

    res = compare_documents(doc_clean.clauses, doc_v2.clauses)

    material_changes = res["material_changes"]
    assert len(material_changes) == 6, f"Expected exactly 6 material changes, got {len(material_changes)}"

    # 1. payment term 30->15 days
    c1 = material_changes[0]
    assert c1["clause_a"] == "4"
    assert c1["kind"] == "duration_or_number"
    assert "thirty" in c1["old"] and "fifteen" in c1["new"]

    # 2. late interest 12%->18%
    c2 = material_changes[1]
    assert c2["clause_a"] == "4"
    assert c2["kind"] == "percentage"
    assert "12%" in c2["old"] and "18%" in c2["new"]

    # 3. non-solicit 12->24 months
    c3 = material_changes[2]
    assert c3["clause_a"] == "8"
    assert c3["kind"] == "duration_or_number"
    assert "twelve" in c3["old"] and "twenty-four" in c3["new"]

    # 4. liability cap "paid or payable" -> "paid"
    c4 = material_changes[3]
    assert c4["clause_a"] == "11"
    assert c4["kind"] == "qualifier_removed_or_added"
    assert "or payable" in c4["old"] and c4["new"] == ""

    # 5. termination for convenience "Either Party" -> "The Client"
    c5 = material_changes[4]
    assert c5["clause_a"] == "12"
    assert c5["kind"] == "party_or_defined_term"
    assert "Either Party" in c5["old"] and "The Client" in c5["new"]

    # 6. notices deemed received "two (2) days after dispatch" -> "on the date of dispatch"
    c6 = material_changes[5]
    assert c6["clause_a"] == "16"
    assert c6["kind"] == "duration_or_number"
    assert "two" in c6["old"] and "date" in c6["new"]


def test_fixture_errors_vs_clean() -> None:
    """errors vs clean: detect added clause 18, and material changes across modified clauses."""
    errors_p = FIXTURES_DIR / "software_services_agreement_india_errors.pdf"
    clean_p = FIXTURES_DIR / "software_services_agreement_india_clean.pdf"

    assert errors_p.exists(), f"Fixture missing: {errors_p}"
    assert clean_p.exists(), f"Fixture missing: {clean_p}"

    doc_errors = parse_document(errors_p.read_bytes())
    doc_clean = parse_document(clean_p.read_bytes())

    res = compare_documents(doc_errors.clauses, doc_clean.clauses)

    # Detect added clause 18 (Stamp Duty)
    added_clauses = [c for c in res["aligned_clauses"] if c["status"] == "added"]
    assert any(c["clause_b_id"] == "18" for c in added_clauses)

    # Detect material changes across clauses 2, 3, 4, 5, 9, 10, 11, 12, 14, 15
    changes = res["material_changes"]
    clauses_affected = {ch["clause_a"] or ch["clause_b"] for ch in changes}

    for expected_cid in ["2", "3", "4", "5", "8", "9", "10", "11", "12", "14", "15"]:
        assert expected_cid in clauses_affected, f"Expected material change in clause {expected_cid}"

    # Verify swapped milestone dates in clause 2
    c2_changes = [ch for ch in changes if (ch["clause_a"] == "2" or ch["clause_b"] == "2")]
    assert any("July" in ch["old"] and "June" in ch["new"] for ch in c2_changes)
    assert any("June" in ch["old"] and "July" in ch["new"] for ch in c2_changes)

    # Verify Act 1940 -> 1996 in clause 14
    c14_changes = [ch for ch in changes if (ch["clause_a"] == "14" or ch["clause_b"] == "14")]
    assert any("1940" in ch["old"] and "1996" in ch["new"] for ch in c14_changes)
