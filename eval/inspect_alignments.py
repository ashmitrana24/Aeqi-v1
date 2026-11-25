"""Inspect alignment mismatch examples between compare_results_v3 and compare_results_v4."""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from clauseguard.clauses.training.cuad_data import _chunk_raw_into_pages, load_cuad_raw
from clauseguard.compare.engine import compare_documents
from clauseguard.parsing.clauses import segment_clauses
from eval.eval_compare import apply_seeded_edits


def main():
    raw_data = load_cuad_raw()
    examples = [
        ("PANDIONTHERAPEUTICSHOLDCOLLC_05_22_2020-EX-10.17-CONSULTING AGREEMENT", "5"),
        ("OPERALTD_04_30_2020-EX-4.14-SERVICE AGREEMENT", "2"),
        ("OPERALTD_04_30_2020-EX-4.14-SERVICE AGREEMENT", "6.5"),
    ]

    for title, target_cid in examples:
        c_data = next(c for c in raw_data if c.get("title") == title)
        context = c_data["paragraphs"][0]["context"]
        pages = _chunk_raw_into_pages(context)
        clauses = segment_clauses(pages)
        rng = random.Random(42)
        clauses_a, clauses_b, gt_changes, alignment_gt = apply_seeded_edits(clauses, rng)
        res = compare_documents(clauses_a, clauses_b)

        engine_map = {}
        sim_map = {}
        for p in res["aligned_clauses"]:
            ca = p.get("clause_a_id")
            cb = p.get("clause_b_id")
            sim = p.get("similarity", 0.0)
            if ca:
                engine_map[ca] = cb
                sim_map[ca] = sim

        print(f"\n==========================================")
        print(f"Contract: {title}")
        print(f"Clause:   {target_cid}")
        print(f"Expected B: {alignment_gt.get(target_cid)}")
        print(f"Actual B:   {engine_map.get(target_cid)}")
        print(f"Similarity: {sim_map.get(target_cid)}")

        ca_obj = next((c for c in clauses_a if c.clause_id == target_cid), None)
        cb_obj = next((c for c in clauses_b if c.clause_id == alignment_gt.get(target_cid)), None)
        if ca_obj:
            print(f"Clause A: id={ca_obj.clause_id}, heading='{ca_obj.heading[:50]}', len={len(ca_obj.text)}, body='{ca_obj.text[:70]}...'")
        if cb_obj:
            print(f"Clause B: id={cb_obj.clause_id}, heading='{cb_obj.heading[:50]}', len={len(cb_obj.text)}, body='{cb_obj.text[:70]}...'")


if __name__ == "__main__":
    main()
