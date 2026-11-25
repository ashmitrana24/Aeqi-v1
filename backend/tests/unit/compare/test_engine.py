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

    # 8. legal_reference (only Act, Section, Article, or statute years)
    assert classify_diff_chunk("1940", "1996", "Conciliation Act, by a sole") == "legal_reference"
    assert classify_diff_chunk("Section 138", "Section 141") == "legal_reference"
    assert classify_diff_chunk("interim relief", "arbitral award") == "scope_or_jurisdiction"

    # 9. place_or_name
    assert classify_diff_chunk("Singapore", "Mumbai") == "place_or_name"
    assert classify_diff_chunk("London", "Delhi", "arbitration seat shall be") == "place_or_name"

    # 10. definition_changed (identified by definitions heading AND touches quoted defined term or phrase after means)
    assert classify_diff_chunk(
        "the amounts payable under Clause 4",
        "the Project Fee and monthly retainer",
        heading="Definitions",
        context='"Fees" means',
    ) == "definition_changed"

    # Specific kinds inside clause 1 / Definitions clause must get their own kinds, NOT definition_changed:
    # shall -> may: modal_or_negation
    assert classify_diff_chunk("shall", "may", clause_id="1", heading="1. Definitions") == "modal_or_negation"
    # $50,000 -> $75,000: amount
    assert classify_diff_chunk("$50,000", "$75,000", clause_id="1", heading="1. Definitions") == "amount"
    # 30 -> 60 days: duration_or_number
    assert classify_diff_chunk("30 days", "60 days", clause_id="1", heading="1. Definitions") == "duration_or_number"
    assert classify_diff_chunk("30", "60", clause_id="1", heading="1. Definitions", context="within days of notice") == "duration_or_number"
    # 15% -> 20%: percentage
    assert classify_diff_chunk("15%", "20%", clause_id="1", heading="1. Definitions") == "percentage"

    # 11. amount in words
    assert classify_diff_chunk("Eight Lakh Fifty Thousand", "Eighteen Lakh Fifty Thousand") == "amount"

    # 12. other (non-material)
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
    """errors vs clean: removed == 0, added == ['18'], clauses 3, 5, 6, 8, 10, 11, 12 modified, 8 retitled & non-compete reported."""
    errors_p = FIXTURES_DIR / "software_services_agreement_india_errors.pdf"
    clean_p = FIXTURES_DIR / "software_services_agreement_india_clean.pdf"

    assert errors_p.exists(), f"Fixture missing: {errors_p}"
    assert clean_p.exists(), f"Fixture missing: {clean_p}"

    doc_errors = parse_document(errors_p.read_bytes())
    doc_clean = parse_document(clean_p.read_bytes())

    res = compare_documents(doc_errors.clauses, doc_clean.clauses)

    # 1. Removed count == 0
    removed_clauses = [c for c in res["aligned_clauses"] if c["status"] == "removed"]
    assert len(removed_clauses) == 0, f"Expected 0 removed clauses, got {len(removed_clauses)}"
    assert res["counts"]["removed"] == 0

    # 2. Added == exactly clause 18 (Stamp Duty)
    added_clauses = [c for c in res["aligned_clauses"] if c["status"] == "added"]
    assert len(added_clauses) == 1
    assert added_clauses[0]["clause_b_id"] == "18"
    assert res["counts"]["added"] == 1

    # 3. Clauses 3, 5, 6, 8, 10, 11, 12 are modified
    modified_by_id = {
        c["clause_a_id"]: c for c in res["aligned_clauses"] if c["status"] == "modified"
    }
    for cid in ["3", "5", "6", "8", "10", "11", "12"]:
        assert cid in modified_by_id, f"Clause {cid} was expected to be modified"

    # 4. Clause 8 is also retitled
    c8_pair = modified_by_id["8"]
    assert c8_pair["retitled"] is True, "Clause 8 was expected to be marked retitled"

    # 5. Clause 8 non-compete removal is reported
    changes = res["material_changes"]
    c8_changes = [ch for ch in changes if (ch["clause_a"] == "8" or ch["clause_b"] == "8")]
    assert any(
        "compete" in (ch["old"].lower() + ch["new"].lower())
        for ch in c8_changes
    ), "Clause 8 non-compete removal was not reported in material changes!"

    # Detect material changes across clauses 2, 3, 4, 5, 8, 9, 10, 11, 12, 14, 15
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


def test_different_footer_page_number_zero_changes() -> None:
    """Same contract with different footer / page number on every page produces 0 changes."""
    base_text_1 = "The Supplier agrees to deliver the software specifications within fifteen days."
    base_text_2 = "The Customer shall review and accept the deliverables within ten business days."

    # Document A with Page 1 / Page 2 footers
    clauses_a = [
        ClauseData(
            order_idx=0,
            clause_id="1",
            heading="Delivery",
            text=f"{base_text_1}\nConfidential Document. For Internal Review Only. Page 1",
            page_start=1,
        ),
        ClauseData(
            order_idx=1,
            clause_id="2",
            heading="Acceptance",
            text=f"{base_text_2}\nConfidential Document. For Internal Review Only. Page 2",
            page_start=2,
        ),
    ]

    # Document B with different pagination / header footer layout
    clauses_b = [
        ClauseData(
            order_idx=0,
            clause_id="1",
            heading="Delivery",
            text=f"{base_text_1}\nPage 1 of 5\nConfidential Document. For Internal Review Only.",
            page_start=1,
        ),
        ClauseData(
            order_idx=1,
            clause_id="2",
            heading="Acceptance",
            text=f"{base_text_2}\nPage 2 of 5\nConfidential Document. For Internal Review Only.",
            page_start=2,
        ),
    ]

    result = compare_documents(clauses_a, clauses_b)
    assert result["counts"]["unchanged"] == 2
    assert result["counts"]["modified"] == 0
    assert result["counts"]["added"] == 0
    assert result["counts"]["removed"] == 0
    assert len(result["material_changes"]) == 0


def test_generic_missed_changes() -> None:
    """Generic unit tests with distinct words and numbers for spelled amounts, places, definitions, scope."""
    # 1. Spelled Indian amounts: Twelve Lakh Seventy-Five Thousand -> Twenty-Five Lakh
    c_amt_a = [
        ClauseData(
            order_idx=0,
            clause_id="4",
            heading="Fees",
            text="The initial retainer fee shall be Twelve Lakh Seventy-Five Thousand Rupees payable on execution.",
        )
    ]
    c_amt_b = [
        ClauseData(
            order_idx=0,
            clause_id="4",
            heading="Fees",
            text="The initial retainer fee shall be Twenty-Five Lakh Rupees payable on execution.",
        )
    ]
    res_amt = compare_documents(c_amt_a, c_amt_b)
    assert res_amt["counts"]["material_changes"] == 1
    assert res_amt["material_changes"][0]["kind"] == "amount"
    assert "Twelve Lakh" in res_amt["material_changes"][0]["old"]
    assert "Twenty-Five Lakh" in res_amt["material_changes"][0]["new"]

    # 2. Place / proper-noun changes: London -> Delhi arbitration seat
    c_seat_a = [
        ClauseData(
            order_idx=0,
            clause_id="14",
            heading="Arbitration",
            text="The seat and venue of arbitration proceedings shall be London.",
        )
    ]
    c_seat_b = [
        ClauseData(
            order_idx=0,
            clause_id="14",
            heading="Arbitration",
            text="The seat and venue of arbitration proceedings shall be Delhi.",
        )
    ]
    res_seat = compare_documents(c_seat_a, c_seat_b)
    assert any(
        ch["kind"] == "place_or_name" and "London" in ch["old"] and "Delhi" in ch["new"]
        for ch in res_seat["material_changes"]
    )

    # 3. Defined-term meaning changes in definitions clauses
    c_def_a = [
        ClauseData(
            order_idx=0,
            clause_id="1",
            heading="Definitions",
            text='"Proprietary Data" means customer records and technical drawings exchanged between the parties.',
        )
    ]
    c_def_b = [
        ClauseData(
            order_idx=0,
            clause_id="1",
            heading="Definitions",
            text='"Proprietary Data" means all trade secrets, customer records, software source code and designs.',
        )
    ]
    res_def = compare_documents(c_def_a, c_def_b)
    assert any(
        ch["kind"] == "definition_changed" for ch in res_def["material_changes"]
    )

    # 4. Scope or jurisdiction change
    c_jur_a = [
        ClauseData(
            order_idx=0,
            clause_id="15",
            heading="Jurisdiction",
            text="The courts of England shall have exclusive jurisdiction over all disputes arising out of this contract.",
        )
    ]
    c_jur_b = [
        ClauseData(
            order_idx=0,
            clause_id="15",
            heading="Jurisdiction",
            text="The courts of England shall have exclusive jurisdiction for interim relief and arbitral award enforcement.",
        )
    ]
    res_jur = compare_documents(c_jur_a, c_jur_b)
    assert any(
        ch["kind"] == "scope_or_jurisdiction" for ch in res_jur["material_changes"]
    )


def test_clause_1_materiality_kinds_own_types() -> None:
    """shall->may, $50,000->$75,000, 30->60 days, 15%->20% inside clause 1 must get their own kinds."""
    text_a = (
        "1. Definitions and Payment Terms: The Customer shall pay $50,000 within 30 days "
        "at 15% interest per annum on overdue balances."
    )
    text_b = (
        "1. Definitions and Payment Terms: The Customer may pay $75,000 within 60 days "
        "at 20% interest per annum on overdue balances."
    )
    clauses_a = [ClauseData(order_idx=0, clause_id="1", heading="1. Definitions and Payment Terms", text=text_a)]
    clauses_b = [ClauseData(order_idx=0, clause_id="1", heading="1. Definitions and Payment Terms", text=text_b)]

    res = compare_documents(clauses_a, clauses_b)
    mc = res["material_changes"]
    kinds = [c["kind"] for c in mc]

    assert "modal_or_negation" in kinds
    assert "amount" in kinds
    assert "duration_or_number" in kinds
    assert "percentage" in kinds
    assert "definition_changed" not in kinds

