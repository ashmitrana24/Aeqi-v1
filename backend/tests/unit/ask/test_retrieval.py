"""Unit tests for Phase 2: BM25 retrieval engine, boosting, and question suggestions."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

from clauseguard.ask.chunking import RetrievalChunk
from clauseguard.ask.retrieval import (
    BM25Index,
    add_defining_chunks,
    expand_short_followup,
    is_overview_query,
    retrieve_evidence,
)
from clauseguard.ask.suggestions import generate_document_suggestions
from clauseguard.db.models import (
    Document,
    DocumentAttributeRow,
    FindingRow,
    RiskSummaryRow,
)


def test_bm25_search_and_label_boosting() -> None:
    c1 = RetrievalChunk(
        chunk_id="1.1",
        clause_id="1.1",
        heading="Governing Law",
        text="This Agreement shall be governed by Delaware law.",
        page_start=1,
        page_end=1,
        word_count=8,
    )
    c2 = RetrievalChunk(
        chunk_id="2.1",
        clause_id="2.1",
        heading="Payment Terms",
        text="Invoices must be paid within thirty days of receipt under Delaware schedule.",
        page_start=1,
        page_end=1,
        word_count=12,
    )

    index = BM25Index([c1, c2])
    # Search without boost
    res = index.search("Delaware governing law", top_k=2)
    assert len(res) == 2
    assert res[0][0].clause_id == "1.1"

    # Search with boost favoring 2.1
    res_boosted = index.search("Delaware", top_k=2, label_boosts={"2.1": 3.0})
    assert res_boosted[0][0].clause_id == "2.1"


def test_expand_short_followup() -> None:
    # Under 6 words
    expanded = expand_short_followup(
        "What about Delaware?",
        last_user_query="What is the governing law of the contract?",
        last_assistant_heading="Governing Law",
    )
    assert "Delaware" in expanded
    assert "Governing Law" in expanded

    # 6 or more words: untouched
    unchanged = expand_short_followup("What is the governing law of Delaware?")
    assert unchanged == "What is the governing law of Delaware?"


def test_is_overview_query() -> None:
    assert is_overview_query("Summarize the risks") is True
    assert is_overview_query("What are the main risks?") is True
    assert is_overview_query("Provide a risk overview of the findings") is True
    assert is_overview_query("What is the termination notice period?") is False


def test_retrieve_evidence_overview_mode() -> None:
    session = MagicMock()
    doc_id = uuid.uuid4()

    # Mock RiskSummaryRow
    mock_risk = MagicMock(spec=RiskSummaryRow)
    mock_risk.score = 65
    mock_risk.band = "high"
    mock_risk.summary = {"headline": "High risk due to critical tampering findings."}

    # Mock FindingRow
    mock_finding = MagicMock(spec=FindingRow)
    mock_finding.severity = "critical"
    mock_finding.type = "incremental_edit_amount"
    mock_finding.explanation = "Contract amount modified after signing"
    mock_finding.evidence = "$1,000,000"

    # Mock DocumentAttributeRow
    mock_attrs = MagicMock(spec=DocumentAttributeRow)
    mock_attrs.governing_law_jurisdiction = "New York"
    mock_attrs.termination_notice_days = 30
    mock_attrs.liability_cap = {"amount": 500000}
    mock_attrs.limitation_of_liability = {"type": "monetary_cap"}

    def mock_get(model, ident):
        if model == RiskSummaryRow:
            return mock_risk
        if model == DocumentAttributeRow:
            return mock_attrs
        return None

    session.get.side_effect = mock_get

    mock_execute = MagicMock()
    mock_execute.scalars.return_value.all.side_effect = [
        [mock_finding],  # findings query
        [],              # clauses query
        [],              # pages query
    ]
    session.execute.return_value = mock_execute

    result = retrieve_evidence(doc_id, "Summarize the risks of this agreement", session=session)
    assert result.is_overview is True
    assert result.overview_block is not None
    assert "HIGH" in result.overview_block
    assert "incremental_edit_amount" in result.overview_block
    assert "New York" in result.overview_block
    assert result.has_sufficient_evidence is True


def test_generate_document_suggestions() -> None:
    session = MagicMock()
    doc_id = uuid.uuid4()

    mock_doc = MagicMock(spec=Document)
    mock_attrs = MagicMock(spec=DocumentAttributeRow)
    mock_attrs.governing_law_jurisdiction = "California"
    mock_attrs.termination_notice_days = 60
    mock_attrs.limitation_of_liability = {"type": "monetary_cap"}
    mock_attrs.auto_renews = True
    mock_attrs.non_compete_duration_months = 12
    mock_attrs.payment_terms_days = 30

    mock_risk = MagicMock(spec=RiskSummaryRow)
    mock_risk.band = "high"

    def mock_get(model, ident):
        if model == Document:
            return mock_doc
        if model == DocumentAttributeRow:
            return mock_attrs
        if model == RiskSummaryRow:
            return mock_risk
        return None

    session.get.side_effect = mock_get

    mock_finding = MagicMock(spec=FindingRow)
    mock_finding.module = "pdf_forensics"
    mock_finding.type = "white_on_white"

    mock_exec = MagicMock()
    mock_exec.scalars.return_value.all.return_value = [mock_finding]
    session.execute.return_value = mock_exec

    response = generate_document_suggestions(doc_id, session)
    assert response.document_id == doc_id
    assert 4 <= len(response.suggestions) <= 6

    questions = [s.question for s in response.suggestions]
    assert any("California" in q for q in questions)
    assert any("termination" in q.lower() or "60" in q for q in questions)
    assert any("hidden" in q.lower() for q in questions)


def test_payment_terms_synonym_expansion_and_retrieval() -> None:
    from clauseguard.ask.retrieval import expand_intent_query

    # 1. Verify synonym expansion contains paid, pay, payable, fees
    expanded, matched_intents = expand_intent_query("What are the payment terms?")
    assert "payment_terms" in matched_intents
    assert any(w in expanded for w in ("paid", "pay", "payable", "fees"))

    # 2. Verify retrieval of clauses mentioning 'paid' (Clause 3) and 'fees due' (Clause 6)
    c_term = RetrievalChunk(
        chunk_id="clause_3",
        clause_id="3",
        heading="Term and Termination",
        text="Client may terminate this Agreement at any time with 15 days written notice, provided that Consultant is paid for Services rendered up to the date of termination.",
        page_start=1,
        page_end=1,
        word_count=24,
    )
    c_ip = RetrievalChunk(
        chunk_id="clause_6",
        clause_id="6",
        heading="Intellectual Property",
        text="All deliverables and intellectual property created by Consultant under this Agreement shall belong exclusively to Client upon full payment of fees due.",
        page_start=1,
        page_end=1,
        word_count=23,
    )
    c_gov = RetrievalChunk(
        chunk_id="clause_14",
        clause_id="14",
        heading="Governing Law",
        text="This Agreement shall be construed in accordance with the laws of India.",
        page_start=2,
        page_end=2,
        word_count=12,
    )

    index = BM25Index([c_term, c_ip, c_gov])
    res = index.search(expanded, top_k=3)
    retrieved_clause_ids = {chunk.clause_id for chunk, _score in res}
    assert "3" in retrieved_clause_ids, "Clause 3 (mentioning 'paid') must be retrieved"
    assert "6" in retrieved_clause_ids, "Clause 6 (mentioning 'payment of fees') must be retrieved"


def test_payment_queries_rank_in_top_3_on_both_contracts() -> None:
    from pathlib import Path

    from clauseguard.ask.chunking import build_retrieval_chunks
    from clauseguard.ask.retrieval import expand_intent_query
    from clauseguard.parsing.parse_document import parse_document

    queries = ["What are the payment terms?", "How much is paid?", "What is the fee amount?"]

    # 1. amount_and_date_discrepancy.pdf (contains clause with heading 'Payment Terms')
    p2 = Path(__file__).resolve().parents[4] / "frontend" / "public" / "samples" / "amount_and_date_discrepancy.pdf"
    parsed2 = parse_document(p2.read_bytes())
    chunks2 = build_retrieval_chunks(parsed2.clauses, pages=parsed2.pages)
    index2 = BM25Index(chunks2)

    for q in queries:
        expanded, _ = expand_intent_query(q)
        res = index2.search(expanded, top_k=6)
        top3_clauses = [c for c, _score in res[:3]]
        # A clause whose heading contains payment, compensation, fee or remuneration must rank in the top 3
        top3_headings = [(c.heading or "").lower() for c in top3_clauses]
        assert any(
            any(w in h for w in ("payment", "compensation", "fee", "remuneration"))
            for h in top3_headings
        ), f"For query '{q}', a payment/compensation/fee clause must rank in top 3. Got headings: {top3_headings}"
        # Specifically, clause 10 'Payment Terms' ranks #1
        assert top3_clauses[0].clause_id == "10"
        assert "Payment Terms" in (top3_clauses[0].heading or "")

    # 2. clean_consulting_agreement.pdf (no explicit Payment heading, but contains clauses 3, 6, 8 with payment terms)
    p1 = Path(__file__).resolve().parents[4] / "frontend" / "public" / "samples" / "clean_consulting_agreement.pdf"
    parsed1 = parse_document(p1.read_bytes())
    chunks1 = build_retrieval_chunks(parsed1.clauses, pages=parsed1.pages)
    index1 = BM25Index(chunks1)

    for q in queries:
        expanded, _ = expand_intent_query(q)
        res = index1.search(expanded, top_k=6)
        top3_ids = [c.clause_id for c, _score in res[:3]]
        # Must retrieve relevant payment-related clauses (e.g. 6 IP upon full payment, 3 Termination payment for services, 8 Scope of services)
        assert any(cid in ("3", "6", "8") for cid in top3_ids), f"For query '{q}', relevant payment clauses must be in top 3. Got ids: {top3_ids}"


def test_retrieval_emptiness_regression() -> None:
    """Regression test for retrieval emptiness bug: assert >= 3 clauses retrieved including gold clause."""
    from clauseguard.ask.eval_answers import setup_evaluation_contracts
    from clauseguard.ask.retrieval import retrieve_evidence
    from clauseguard.db.session import get_session

    with get_session() as s:
        # Ensure contracts are seeded
        contract_map = setup_evaluation_contracts(s)

        # 1. q_syn_01 on synthetic SaaS agreement
        doc_saas_id = contract_map["synth_saas_01"]
        res_saas = retrieve_evidence(
            doc_saas_id,
            "What is the governing law of this SaaS agreement?",
            session=s,
            top_k=5,
        )
        saas_ids = [str(c.clause_id) for c in res_saas.chunks]
        assert len(saas_ids) >= 3, f"Expected >= 3 clauses retrieved for q_syn_01, got {len(saas_ids)}: {saas_ids}"
        assert "6.1" in saas_ids, f"Gold clause '6.1' must be retrieved for q_syn_01, got: {saas_ids}"
        assert saas_ids[0] == "6.1", f"Gold clause '6.1' should be top-ranked, got {saas_ids[0]}"

        # 2. q_cuad_01 on Adams Golf endorsement agreement (CUAD)
        doc_cuad_id = contract_map["cuad_doc_01"]
        res_cuad = retrieve_evidence(
            doc_cuad_id,
            "Which state's law governs the Adams Golf endorsement agreement?",
            session=s,
            top_k=5,
        )
        cuad_ids = [str(c.clause_id) for c in res_cuad.chunks]
        assert len(cuad_ids) >= 3, f"Expected >= 3 clauses retrieved for q_cuad_01, got {len(cuad_ids)}: {cuad_ids}"
        assert "14" in cuad_ids, f"Gold clause '14' must be retrieved for q_cuad_01, got: {cuad_ids}"
        assert cuad_ids[0] == "14", f"Gold clause '14' should be top-ranked, got {cuad_ids[0]}"






def _chunk(cid: str, text: str) -> RetrievalChunk:
    return RetrievalChunk(chunk_id=cid, clause_id=cid, heading=None, text=text,
                          page_start=1, page_end=1, word_count=len(text.split()))


def test_add_defining_chunks_pulls_in_definition_of_term_used() -> None:
    defs = _chunk("1", '"Term" means the two year period from the Effective Date. "Launch Date" means the day of launch.')
    term = _chunk("5.1", "This Agreement shall continue for the Term.")
    other = _chunk("9", "Notices must be in writing.")
    chunks, scores = add_defining_chunks("What is the term of the agreement?", [term], [3.0], [defs, term, other])
    assert [c.chunk_id for c in chunks] == ["5.1", "1"]
    assert scores == [3.0, 3.0]  # appended at the lowest score, so evidence checks are unchanged


def test_add_defining_chunks_ignores_terms_unrelated_to_question() -> None:
    defs = _chunk("1", '"Launch Date" means the day of launch.')
    used = _chunk("4", "Fees start on the Launch Date.")
    chunks, _ = add_defining_chunks("What are the fees?", [used], [2.0], [defs, used])
    assert [c.chunk_id for c in chunks] == ["4"]


def test_add_defining_chunks_ignores_terms_not_used_in_retrieved_text() -> None:
    defs = _chunk("1", '"Term" means two years.')
    unrelated = _chunk("7", "Payment is due monthly.")
    chunks, _ = add_defining_chunks("What is the term?", [unrelated], [1.0], [defs, unrelated])
    assert [c.chunk_id for c in chunks] == ["7"]
