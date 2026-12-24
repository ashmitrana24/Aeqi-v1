"""Retrieval over contracts seeded in the test database."""

from __future__ import annotations

import pytest


@pytest.mark.integration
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
