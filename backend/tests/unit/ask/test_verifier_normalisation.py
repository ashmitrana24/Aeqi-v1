"""Unit tests for grounding verifier Unicode normalisation and abstention handling."""


from __future__ import annotations

import pytest

from clauseguard.ask.answer import (
    is_abstention_answer,
    normalize_for_verification,
    verify_grounding,
)
from clauseguard.ask.chunking import RetrievalChunk


def test_normalize_for_verification_hyphens_and_quotes():
    # Non-breaking hyphen \u2011, en-dash \u2013, em-dash \u2014, minus \u2212
    raw = "Net\u201145 term\u2013limits liability\u2014cap \u2212500"
    norm = normalize_for_verification(raw)
    assert norm == "Net-45 term-limits liability-cap -500"

    # Curly double quotes \u201c \u201d, curly single quotes \u2018 \u2019
    raw_quotes = "“Delaware law” and ‘thirty days’"
    norm_quotes = normalize_for_verification(raw_quotes)
    assert norm_quotes == '"Delaware law" and \'thirty days\''


def test_normalize_for_verification_spaces():
    # Non-breaking space \u00a0, narrow non-breaking space \u202f, thin space \u2009
    raw = "Rs.\u202f50,00,000\u00a0(Fifty\u2009Lakhs)"
    norm = normalize_for_verification(raw)
    assert norm == "Rs. 50,00,000 (Fifty Lakhs)"


def test_exact_net_45_non_breaking_hyphen_and_curly_quotes():
    # Context in contract
    chunk = RetrievalChunk(
        chunk_id="3.1",
        clause_id="3.1",
        heading="Fees and Payment Terms",
        text="Customer shall pay all fees within forty-five (45) days of the invoice date (Net 45). Late payments incur interest at 1.5% per month.",
        page_start=1,
        page_end=1,
        word_count=25,
    )

    # Generated answer with curly quotes, non-breaking hyphen (\u2011), and narrow NBSP (\u202f)
    answer = (
        "The agreement states that “Customer shall pay all fees within forty\u2011five (45) days of the invoice date (Net\u202f45)” "
        "and “late payments incur interest at 1.5% per month” [3.1]."
    )

    result = verify_grounding(answer, [chunk])
    assert result.is_grounded is True
    assert len(result.unverified_quotes) == 0
    assert len(result.unverified_clause_ids) == 0
    assert result.kind == "answered"


def test_quote_case_insensitivity():
    chunk = RetrievalChunk(
        chunk_id="1",
        clause_id="1",
        heading="Governing Law",
        text="This Agreement shall be governed by and construed under the laws of the State of Delaware.",
        page_start=1,
        page_end=1,
        word_count=15,
    )

    # Model quotes with lowercase casing
    answer = 'The contract is governed by "the laws of the state of delaware" [1].'
    result = verify_grounding(answer, [chunk])
    assert result.is_grounded is True
    assert len(result.unverified_quotes) == 0


def test_abstention_answers_verified_without_citations():
    # Standard prefix
    ans1 = "The contract does not say what the employee 401(k) matching percentage is."
    res1 = verify_grounding(ans1, [])
    assert res1.is_grounded is True
    assert res1.kind == "abstention"
    assert len(res1.unverified_clause_ids) == 0
    assert len(res1.unverified_quotes) == 0

    # Phrase variants
    ans2 = "The provided contract excerpts do not contain sufficient information to answer this question."
    res2 = verify_grounding(ans2, [])
    assert res2.is_grounded is True
    assert res2.kind == "abstention"

    ans3 = "The agreement does not specify dental insurance coverage under Schedule D."
    res3 = verify_grounding(ans3, [])
    assert res3.is_grounded is True
    assert res3.kind == "abstention"


def test_failing_q_syn_03_shortened_quote_dropping_not_flagged():
    """Unit test for q_syn_03: A shortened quote dropping 'not' reverses meaning and must be flagged."""
    RetrievalChunk(
        chunk_id="5.1",
        clause_id="5.1",
        heading="Limitation of Liability",
        text="In no event shall either party's aggregate liability under this agreement exceed the total fees paid or payable by Customer in the twelve (12) months preceding the claim.",
        page_start=1,
        page_end=1,
        word_count=30,
    )

    # In q_syn_03, the model output an ellipsis quote that omitted 'shall not' / reversed meaning:
    # "either party's aggregate liability ... shall exceed the total fees..."

    # Wait, in the source text: "In no event shall either party's aggregate liability under this agreement exceed..."
    # The source says: "In no event shall either party's aggregate liability ... exceed"
    # The model omitted "In no event" before the quote, so the quote asserted "shall exceed", meaning the opposite!
    # Let's test both variants:
    # Variant A: Source text has 'shall not exceed', quote has '... shall exceed'
    chunk_neg = RetrievalChunk(
        chunk_id="5.1",
        clause_id="5.1",
        heading="Limitation of Liability",
        text="Supplier's aggregate liability under this Agreement shall not exceed Rs. 25,00,000.",
        page_start=1,
        page_end=1,
        word_count=10,
    )
    answer_dropped_not = 'Supplier states that "Supplier\'s aggregate liability ... shall exceed Rs. 25,00,000." [5.1]'
    res_dropped_not = verify_grounding(answer_dropped_not, [chunk_neg])
    assert res_dropped_not.is_grounded is False
    assert len(res_dropped_not.unverified_quotes) > 0
    assert any("not" in w for w in res_dropped_not.warnings)


def test_valid_ellipsis_quote_and_markdown_stripping():
    """Verifies that legitimate ellipsis quotes and markdown bold inside quotes are accepted."""
    chunk = RetrievalChunk(
        chunk_id="7.2",
        clause_id="7.2",
        heading="Non-Solicitation",
        text="Client agrees not to solicit or hire CynergisTek cybersecurity engineers for eighteen (18) months following project completion.",
        page_start=1,
        page_end=1,
        word_count=18,
    )

    # 1. Markdown bold inside quotation marks
    ans_bold = 'The clause states: "**Client agrees not to solicit or hire CynergisTek cybersecurity engineers**" [7.2].'
    res_bold = verify_grounding(ans_bold, [chunk])
    assert res_bold.is_grounded is True
    assert len(res_bold.unverified_quotes) == 0

    # 2. Legitimate ellipsis quote omitting neutral words without altering negation
    ans_ellipsis = 'Client agrees that "Client agrees not to solicit ... for eighteen (18) months following project completion." [7.2]'
    res_ellipsis = verify_grounding(ans_ellipsis, [chunk])
    assert res_ellipsis.is_grounded is True
    assert len(res_ellipsis.unverified_quotes) == 0

    # 3. Parenthetical citation mapping to heading
    ans_paren = 'Client agrees to the restriction (Non-Solicitation).'
    res_paren = verify_grounding(ans_paren, [chunk])
    assert res_paren.is_grounded is True
    assert len(res_paren.unrecognized_citations) == 0


def test_fabricated_quote_on_clause_3_must_fail():
    """Regression test: A fabricated quote not present in clause 3 verbatim must fail verification."""
    clause_3_chunk = RetrievalChunk(
        chunk_id="3",
        clause_id="3",
        heading="Termination",
        text=(
            "Either Party may terminate this Agreement by giving 15 days' written notice to the other Party. Either Party\n"
            "may terminate immediately upon written notice if the other Party commits a material breach that is not cured\n"
            "within thirty (30) days of receipt of written notice of such breach. Upon termination, Delta Enterprises Ltd. shall\n"
            "pay for all Services rendered up to the date of termination."
        ),
        page_start=1,
        page_end=1,
        word_count=55,
    )

    fabricated_answer = 'Clause 3 provides that upon termination Delta "shall pay a penalty fee of $50,000 upon termination" [3].'
    res = verify_grounding(fabricated_answer, [clause_3_chunk])
    assert res.is_grounded is False
    assert len(res.unverified_quotes) > 0
    assert "shall pay a penalty fee of $50,000 upon termination" in res.unverified_quotes


def test_abstention_rule_bare_reference_does_not_count():
    """A partial answer containing an abstention phrase and a bare reference without a verified quote remains an abstention."""
    chunk = RetrievalChunk(
        chunk_id="6",
        clause_id="6",
        heading="Intellectual Property",
        text="All intellectual property developed by Consultant shall be owned by Delta Enterprises Ltd. upon full payment of fees.",
        page_start=1,
        page_end=1,
        word_count=18,
    )

    # 1. Bare reference without quote: remains abstention
    bare_ref = "The contract does not specify payment terms [6]."
    assert is_abstention_answer(bare_ref, [chunk]) is True
    res_bare = verify_grounding(bare_ref, [chunk])
    assert res_bare.kind == "abstention"
    assert res_bare.is_grounded is True

    # 2. Grounded partial answer with verified quote: recognized as answered
    partial_grounded = 'The contract does not set a fee schedule, but IP transfers "upon full payment" of fees [6].'
    assert is_abstention_answer(partial_grounded, [chunk]) is False
    res_grounded = verify_grounding(partial_grounded, [chunk])
    assert res_grounded.kind == "answered"
    assert res_grounded.is_grounded is True
    assert len(res_grounded.unverified_quotes) == 0


@pytest.mark.parametrize(
    "clause_id_in_db,cited_text,expected_valid",
    [
        ("2", "The warranty is 12 months [Section 2].", True),
        ("Section 2", "The warranty is 12 months [Section 2].", True),
        ("Section 2", "The warranty is 12 months [2].", True),
        ("2.0", "The warranty is 12 months [Section 2.0].", True),
        ("5", "The warranty is 12 months [Section 2].", False),
    ],
)
def test_section_id_mapping_and_prefix_mismatch(clause_id_in_db: str, cited_text: str, expected_valid: bool) -> None:
    """[Section 2] maps to clause 2, and the 'Section X' ids case from q_syn_13."""
    chunk = RetrievalChunk(
        chunk_id=clause_id_in_db,
        clause_id=clause_id_in_db,
        heading="Warranty",
        text="The warranty is 12 months from delivery.",
        page_start=1,
        page_end=1,
        word_count=7,
    )
    res = verify_grounding(cited_text, [chunk])
    assert res.is_grounded is expected_valid


def test_non_breaking_hyphen_keyword_matching_q_syn_06() -> None:
    """Non-breaking hyphen U+2011 in answer matches standard hyphen keyword 'non-compete' and verifies quote."""
    # Answer containing real U+2011 non-breaking hyphen
    answer_text = "The non\u2011compete period following termination is twelve (12) months [7]."
    keyword = "non-compete"

    # Fails without the fix because U+2011 != ASCII '-' (ord('\u2011') == 8209 vs ord('-') == 45)
    assert keyword not in answer_text, "Raw string contains U+2011, so ASCII 'non-compete' is not present"

    # Normalised answer maps U+2011 to standard ASCII '-'
    norm_ans = normalize_for_verification(answer_text).lower()
    norm_kw = normalize_for_verification(keyword).lower()
    assert norm_kw in norm_ans, "Normalized answer must match standard ASCII 'non-compete'"

    # Also verify grounding quote matching with U+2011 against standard ASCII chunk
    chunk = RetrievalChunk(
        chunk_id="7",
        clause_id="7",
        heading="Non-Compete",
        text="The non-compete period following termination is twelve (12) months.",
        page_start=1,
        page_end=1,
        word_count=10,
    )
    quoted_ans = 'The "non\u2011compete period following termination is twelve (12) months" [7].'
    res = verify_grounding(quoted_ans, [chunk])
    assert res.is_grounded is True, f"Verifier must match U+2011 quote to ASCII chunk text: {res.warnings}"


@pytest.mark.parametrize(
    "quote_whitespace,expected_grounded",
    [
        ('The agreement was dated "April\u202f14,\u202f2014" [1].', True),
        ('The agreement was dated "April 14, 2014" [1].', True),
        ('The fee is "Rs.\u202f50,00,000" [1].', True),
        ('The agreement was dated "April\u202f15,\u202f2014" [1].', False),
    ],
)
def test_u202f_narrow_nbsp_quote_in_verifier(quote_whitespace: str, expected_grounded: bool) -> None:
    """A quote containing U+202F narrow no-break space verifies correctly against standard whitespace."""
    chunk = RetrievalChunk(
        chunk_id="1",
        clause_id="1",
        heading="Effective Date",
        text="The agreement was dated April 14, 2014 and the fee is Rs. 50,00,000.",
        page_start=1,
        page_end=1,
        word_count=14,
    )
    res = verify_grounding(quote_whitespace, [chunk])
    assert res.is_grounded is expected_grounded
    if expected_grounded:
        assert len(res.unverified_quotes) == 0
    else:
        assert len(res.unverified_quotes) > 0


def test_quote_punctuation_and_line_break_colon_case_passes():
    """Item 1: Colon and line break difference between contract and quote must pass verification."""
    chunk = RetrievalChunk(
        chunk_id="4.1",
        clause_id="4.1",
        heading="Fees and Payment",
        text="The total fixed fee for the Deliverables is:\nRs. 18,50,000 (Rupees Eighteen Lakh Fifty Thousand Only).",
        page_start=1,
        page_end=1,
        word_count=18,
    )
    answer = 'The contract provides "...Deliverables is Rs. 18,50,000 (Rupees Eighteen Lakh Fifty Thousand Only)" [4.1].'
    res = verify_grounding(answer, [chunk])
    assert res.is_grounded is True
    assert len(res.unverified_quotes) == 0


def test_safety_check_one_changed_digit_must_fail():
    """Item 1 safety test: One changed digit (18,50,000 to 18,05,000) MUST fail verification."""
    chunk = RetrievalChunk(
        chunk_id="4.1",
        clause_id="4.1",
        heading="Fees and Payment",
        text="The total fixed fee for the Deliverables is:\nRs. 18,50,000 (Rupees Eighteen Lakh Fifty Thousand Only).",
        page_start=1,
        page_end=1,
        word_count=18,
    )
    answer = 'The fee is "...Deliverables is Rs. 18,05,000 (Rupees Eighteen Lakh Fifty Thousand Only)" [4.1].'
    res = verify_grounding(answer, [chunk])
    assert res.is_grounded is False
    assert len(res.unverified_quotes) > 0


def test_safety_check_one_changed_word_must_fail():
    """Item 1 safety test: One changed word MUST fail verification."""
    chunk = RetrievalChunk(
        chunk_id="4.1",
        clause_id="4.1",
        heading="Fees and Payment",
        text="The total fixed fee for the Deliverables is:\nRs. 18,50,000 (Rupees Eighteen Lakh Fifty Thousand Only).",
        page_start=1,
        page_end=1,
        word_count=18,
    )
    answer = 'The fee is "...Deliverables was Rs. 18,50,000 (Rupees Eighteen Lakh Fifty Thousand Only)" [4.1].'
    res = verify_grounding(answer, [chunk])
    assert res.is_grounded is False
    assert len(res.unverified_quotes) > 0


def test_safety_check_dropped_not_must_fail():
    """Item 1 safety test: A dropped 'not' MUST fail verification."""
    chunk = RetrievalChunk(
        chunk_id="14.5",
        clause_id="14.5",
        heading="Assignment",
        text="Partner shall not assign this Agreement without prior written approval.",
        page_start=1,
        page_end=1,
        word_count=11,
    )
    answer = 'The agreement states "Partner shall assign this Agreement without prior written approval" [14.5].'
    res = verify_grounding(answer, [chunk])
    assert res.is_grounded is False
    assert len(res.unverified_quotes) > 0


def test_safety_check_swapped_party_name_must_fail():
    """Item 1 safety test: A swapped party name / party variant MUST fail verification."""
    chunk = RetrievalChunk(
        chunk_id="Preamble",
        clause_id="Preamble",
        heading="Parties",
        text="Agreement by and between Vertex Ledger Technologies Private Limited and Kalpavriksha Digital Solutions LLP.",
        page_start=1,
        page_end=1,
        word_count=14,
    )
    answer = 'The party is "Vertex Ledgers Technologies Private Limited" [Preamble].'
    res = verify_grounding(answer, [chunk])
    assert res.is_grounded is False
    assert len(res.unverified_quotes) > 0


def test_safety_check_reordered_pair_of_words_must_fail():
    """Item 1 safety test: A reordered pair of words MUST fail verification."""
    chunk = RetrievalChunk(
        chunk_id="4.1",
        clause_id="4.1",
        heading="Fees and Payment",
        text="The total fixed fee for the Deliverables is Rs. 18,50,000.",
        page_start=1,
        page_end=1,
        word_count=11,
    )
    answer = 'The contract specifies the "fixed total fee for the Deliverables" [4.1].'
    res = verify_grounding(answer, [chunk])
    assert res.is_grounded is False
    assert len(res.unverified_quotes) > 0


def test_plain_total_in_text_passes_without_label():
    """Item 2 test: A plain total that is literally in the text passes without any calculation label."""
    chunk = RetrievalChunk(
        chunk_id="4.1",
        clause_id="4.1",
        heading="Fees and Payment",
        text="The total fixed fee for the Deliverables is Rs. 18,50,000.",
        page_start=1,
        page_end=1,
        word_count=11,
    )
    answer = "The total fixed fee for the Deliverables is Rs. 18,50,000 [4.1]."
    res = verify_grounding(answer, [chunk])
    assert res.is_grounded is True
    assert len(res.unverified_monetary_amounts) == 0


def test_calculated_total_labelled_with_inputs_passes():
    """Item 2 test: A calculated total not in text is valid when labelled as calculated with inputs; unlabelled fails."""
    chunk = RetrievalChunk(
        chunk_id="4.1",
        clause_id="4.1",
        heading="Fees and Payment",
        text="The fixed fee is Rs. 18,50,000 and GST is Rs. 3,63,000.",
        page_start=1,
        page_end=1,
        word_count=13,
    )

    # 1. Labelled calculation with inputs: passes
    ans_labelled = (
        "The fee is Rs. 18,50,000 and GST is Rs. 3,63,000 [4.1]. "
        "Calculated: Rs. 18,50,000 + Rs. 3,63,000 = Rs. 22,13,000 [4.1]."
    )
    res_labelled = verify_grounding(ans_labelled, [chunk])
    assert res_labelled.is_grounded is True
    assert len(res_labelled.unverified_monetary_amounts) == 0

    # 2. Unlabelled calculation: fails because Rs. 22,13,000 is not in text and not labelled
    ans_unlabelled = (
        "The fee is Rs. 18,50,000 and GST is Rs. 3,63,000 [4.1], "
        "so the overall amount payable is Rs. 22,13,000 [4.1]."
    )
    res_unlabelled = verify_grounding(ans_unlabelled, [chunk])
    assert res_unlabelled.is_grounded is False
    assert any("22,13,000" in m for m in res_unlabelled.unverified_monetary_amounts)

    # 3. Calculated figure presented as a quote: MUST fail
    ans_quoted = 'The agreement provides that "overall amount payable is Rs. 22,13,000" [4.1].'
    res_quoted = verify_grounding(ans_quoted, [chunk])
    assert res_quoted.is_grounded is False


def test_clause_with_open_integrity_finding_includes_note(monkeypatch: pytest.MonkeyPatch):
    """Item 2 test: If the document has an open integrity finding on the clause, Ask includes a short note."""
    import uuid
    from unittest.mock import MagicMock

    from clauseguard.ask.answer import execute_ask
    from clauseguard.ask.retrieval import RetrievalResult
    from clauseguard.config import Settings
    from clauseguard.llm.fake import FakeProvider

    chunk = RetrievalChunk(
        chunk_id="4.1",
        clause_id="4.1",
        heading="Fees and Payment",
        text="The total fixed fee for the Deliverables is Rs. 18,50,000.",
        page_start=1,
        page_end=1,
        word_count=11,
    )
    ret_res = RetrievalResult(
        chunks=[chunk],
        scores=[15.0],
        is_overview=False,
        overview_block=None,
        has_sufficient_evidence=True,
    )
    monkeypatch.setattr("clauseguard.ask.answer.retrieve_evidence", lambda *args, **kwargs: ret_res)

    fake_p = FakeProvider()
    fake_p.queue_response("The total fixed fee for the Deliverables is Rs. 18,50,000 [4.1].")
    monkeypatch.setattr("clauseguard.ask.answer.get_provider", lambda _cfg: fake_p)

    # Mock finding row in DB
    mock_finding = MagicMock()
    mock_finding.clause_ref = "4.1"
    mock_finding.type = "figure_words_mismatch"
    mock_finding.details = {"title": "figure and words disagree"}
    mock_finding.explanation = "Figure Rs. 18,50,000 does not match words Eight Lakh Fifty Thousand"
    mock_finding.feedback = None

    mock_session = MagicMock()
    mock_exec = MagicMock()
    mock_exec.scalars.return_value.all.return_value = [mock_finding]
    mock_session.execute.return_value = mock_exec

    cfg = Settings(llm_provider="fake")
    doc_id = uuid.uuid4()

    res = execute_ask(
        document_id=doc_id,
        question="What is the total fee?",
        session=mock_session,
        cfg=cfg,
    )

    assert res.verification.is_grounded is True
    assert "Note:" in res.answer
    assert "4.1" in res.answer
    assert "figure and words disagree" in res.answer




