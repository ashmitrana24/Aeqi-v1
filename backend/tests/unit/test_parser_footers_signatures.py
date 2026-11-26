"""Tests for parser footer stripping, signature block separation, and Ask citations."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from clauseguard.ask.answer import build_citations
from clauseguard.ask.chunking import build_retrieval_chunks
from clauseguard.ask.retrieval import BM25Index
from clauseguard.parsing.clauses import segment_clauses
from clauseguard.parsing.parse_document import parse_document
from clauseguard.schemas.parsed import PageModel


def make_page(page_no: int, text: str) -> PageModel:
    """Helper to construct valid PageModel instances for parser tests."""
    return PageModel(
        page_no=page_no,
        text=text,
        width=612.0,
        height=792.0,
        char_count=len(text),
    )


@pytest.mark.unit
def test_footer_on_every_page_is_stripped() -> None:
    """Header/footer lines repeating on 2 or more distinct pages must be stripped."""
    pages = [
        make_page(
            1,
            (
                "Global Enterprise Services Master Agreement\n"
                "1. Definitions\n"
                "Definitions clause text here on page one.\n"
                "Acme Corp Confidential - Page 1\n"
            ),
        ),
        make_page(
            2,
            (
                "Global Enterprise Services Master Agreement\n"
                "2. Fees and Billing\n"
                "Fees and payment terms on page two.\n"
                "Acme Corp Confidential - Page 2\n"
            ),
        ),
        make_page(
            3,
            (
                "Global Enterprise Services Master Agreement\n"
                "3. Governing Law\n"
                "Governing law terms on page three.\n"
                "Acme Corp Confidential - Page 3\n"
            ),
        ),
    ]

    clauses = segment_clauses(pages)
    for c in clauses:
        assert "Global Enterprise Services Master Agreement" not in c.text
        assert "Acme Corp Confidential" not in c.text


@pytest.mark.unit
def test_identical_body_line_on_different_pages_in_middle_is_kept() -> None:
    """An identical body line on two different pages, in the middle of the page, is KEPT."""
    shared_body_line = "See Schedule 1 attached hereto for details regarding payment milestones."
    pages = [
        make_page(
            1,
            (
                "Acme Master Services Agreement Header\n"
                "1. Scope of Work\n"
                "The contractor shall perform software development services.\n"
                f"{shared_body_line}\n"
                "All deliverables must comply with specifications.\n"
                "Acme Corp Confidential - Page 1\n"
            ),
        ),
        make_page(
            2,
            (
                "Acme Master Services Agreement Header\n"
                "2. Payment Terms\n"
                "Invoices shall be submitted monthly.\n"
                f"{shared_body_line}\n"
                "Interest shall accrue on late payments.\n"
                "Acme Corp Confidential - Page 2\n"
            ),
        ),
    ]

    clauses = segment_clauses(pages)
    c1 = next(c for c in clauses if c.clause_id == "1")
    c2 = next(c for c in clauses if c.clause_id == "2")

    # Running header and footer on every page must be stripped
    for c in (c1, c2):
        assert "Acme Master Services Agreement Header" not in c.text
        assert "Acme Corp Confidential" not in c.text

    # The identical body line in the middle of each page must be KEPT in both clauses
    assert shared_body_line in c1.text
    assert shared_body_line in c2.text


@pytest.mark.unit
def test_legitimate_sentence_repeated_twice_on_one_page_is_kept() -> None:
    """A legitimate sentence repeated twice on the same page must NOT be stripped."""
    repeated_sentence = "Time is of the essence for all delivery obligations hereunder."
    pages = [
        make_page(
            1,
            (
                "1. Delivery Schedule\n"
                f"{repeated_sentence}\n"
                "Contractor shall deliver goods according to Exhibit A.\n"
                f"{repeated_sentence}\n\n"
                "2. Payment Terms\n"
                "Invoices are payable within 30 days.\n"
            ),
        ),
    ]

    clauses = segment_clauses(pages)
    delivery_clause = next(c for c in clauses if c.clause_id == "1")
    assert delivery_clause.text.count(repeated_sentence) == 2


@pytest.mark.unit
def test_signature_block_becomes_its_own_segment() -> None:
    """Signature formula and signature lines must be separated into a distinct 'SIG' segment."""
    pages = [
        make_page(
            1,
            (
                "1. Term\n"
                "This agreement lasts for two years.\n\n"
                "IN WITNESS WHEREOF, the parties hereto have caused this Agreement to be executed.\n"
                "By: /s/ John Doe\n"
                "Name: John Doe\n"
                "Title: CEO\n"
                "By: /s/ Jane Smith\n"
                "Name: Jane Smith\n"
                "Title: Vice President\n"
            ),
        ),
    ]

    clauses = segment_clauses(pages)
    clause_ids = [c.clause_id for c in clauses]
    assert "1" in clause_ids
    assert "SIG" in clause_ids

    sig_clause = next(c for c in clauses if c.clause_id == "SIG")
    assert sig_clause.heading == "Signatures"
    assert sig_clause.kind == "signatures"
    assert "/s/ John Doe" in sig_clause.text
    assert "/s/ Jane Smith" in sig_clause.text

    # Term clause must NOT contain the signature block
    term_clause = next(c for c in clauses if c.clause_id == "1")
    assert "IN WITNESS WHEREOF" not in term_clause.text
    assert "/s/ John Doe" not in term_clause.text


@pytest.mark.unit
def test_clause_text_of_three_fixtures_contains_no_footer_text() -> None:
    """Clause text of the three fixture PDFs must not contain any repeated footer/watermark text."""
    fixtures_dir = Path(__file__).resolve().parents[1] / "fixtures" / "compare"
    fixture_files = [
        "software_services_agreement_india_clean.pdf",
        "software_services_agreement_india_clean_v2.pdf",
        "software_services_agreement_india_errors.pdf",
    ]

    for fname in fixture_files:
        fpath = fixtures_dir / fname
        assert fpath.exists(), f"Fixture file not found: {fpath}"
        with open(fpath, "rb") as f:
            doc = parse_document(f.read())

        for c in doc.clauses:
            lower_text = c.text.lower()
            assert "sample document for software testing" not in lower_text, (
                f"Found footer text in {fname} clause {c.clause_id}"
            )
            assert "all parties and figures are fictional" not in lower_text, (
                f"Found footer text in {fname} clause {c.clause_id}"
            )


@pytest.mark.unit
def test_ask_citations_never_present_signature_segment_as_numbered_clause() -> None:
    """Ask citations must represent the signature segment as 'SIG' / 'Signatures', never as a numbered clause."""
    pages = [
        make_page(
            1,
            (
                "1. Scope\n"
                "The scope of work is consulting.\n\n"
                "IN WITNESS WHEREOF the parties have signed.\n"
                "By: /s/ Alice\n"
                "By: /s/ Bob\n"
            ),
        ),
    ]

    clauses = segment_clauses(pages)
    chunks = build_retrieval_chunks(clauses, pages=pages)
    citations = build_citations(chunks)

    sig_citations = [c for c in citations if c.clause_id == "SIG" or c.heading == "Signatures"]
    assert len(sig_citations) >= 1

    for sc in sig_citations:
        assert sc.clause_id == "SIG"
        assert sc.heading == "Signatures"
        # Must never match a numbered clause pattern (e.g. 1, 1.1, Section 2)
        assert not re.match(r"^\d+(\.\d+)*$", sc.clause_id)
        assert not re.match(r"^(?:Section|Clause|Sec\.?)\s*\d+", sc.clause_id, re.I)


@pytest.mark.unit
def test_ask_can_retrieve_and_cite_sig_segment() -> None:
    """Verify that Ask's retrieval index can search, retrieve, and cite the SIG segment."""
    pages = [
        make_page(
            1,
            (
                "1. Scope\n"
                "The contractor shall perform software development.\n\n"
                "IN WITNESS WHEREOF the parties executed this agreement.\n"
                "By: /s/ Vikram Patel, Managing Director\n"
                "By: /s/ Sarah Connor, Authorized Signatory\n"
            ),
        ),
    ]

    clauses = segment_clauses(pages)
    chunks = build_retrieval_chunks(clauses, pages=pages)
    index = BM25Index(chunks)

    # Query specifically seeking signatories / execution evidence
    query = "Who signed the agreement or what are the signatures?"
    ranked = index.search(query, top_k=3)

    retrieved_chunk_ids = [chunk.chunk_id for chunk, _ in ranked]
    assert "SIG" in retrieved_chunk_ids

    # Check generated citations from top retrieved chunks
    top_chunks = [chunk for chunk, _ in ranked]
    sig_chunk = next(chunk for chunk in top_chunks if chunk.chunk_id == "SIG")
    assert "/s/ Vikram Patel" in sig_chunk.text

    citations = build_citations(top_chunks)
    sig_cite = next(c for c in citations if c.clause_id == "SIG")
    assert sig_cite.heading == "Signatures"
    assert "IN WITNESS WHEREOF" in sig_cite.text_snippet
