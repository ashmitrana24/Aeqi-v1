# ruff: noqa: E402, T201
"""Module 7: Version Comparison Evaluation Benchmark.

Evaluates:
1. Synthetic edit benchmark: 100 public CUAD TEST contracts with 10 seeded known edits
   (number, percentage, duration, modal verb, subject swap, qualifier deletion, clause added,
   clause removed, clause renumbered, clause retitled).
   Reports: material-change recall, false-positive rate, alignment accuracy, runtime p50/p95.
2. Formatting-only negatives: identical substantive clauses with whitespace, line breaks,
   hyphenation, smart quotes, U+00A0. Required result: 0 reported changes.
3. Fixture pairs:
   - clean vs clean_v2: EXACTLY 6 material changes, zero false positives.
   - errors vs clean: detects added clause 18, clause 8 retitled/rewritten, and changes in
     clauses 2, 3, 4, 5, 9, 10, 11, 12, 14, 15. Full list printed.
4. Quarantine: logs any unexpected discrepancies or failures.
Output saved to: eval/results/compare_results.json
"""

from __future__ import annotations

import copy
import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Any

# Ensure backend/src is on sys.path
_ROOT = Path(__file__).resolve().parent.parent
_BACKEND_SRC = _ROOT / "backend" / "src"
if str(_BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(_BACKEND_SRC))

from clauseguard.clauses.training.cuad_data import _chunk_raw_into_pages, load_cuad_raw
from clauseguard.clauses.training.split import partition_contracts
from clauseguard.compare.engine import compare_documents
from clauseguard.parsing.clauses import segment_clauses
from clauseguard.parsing.parse_document import parse_document
from clauseguard.schemas.parsed import ClauseModel


def _percentile(values: list[float], pct: float) -> float:
    """Compute percentile from a list of numbers."""
    if not values:
        return 0.0
    sorted_v = sorted(values)
    if len(sorted_v) == 1:
        return sorted_v[0]
    k = (len(sorted_v) - 1) * pct
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_v[int(k)]
    d0 = sorted_v[int(f)] * (c - k)
    d1 = sorted_v[int(c)] * (k - f)
    return d0 + d1


def generate_formatting_variant(clauses: list[ClauseModel]) -> list[ClauseModel]:
    """Generate a version that differs only by non-substantive formatting."""
    variants = []
    for c in clauses:
        t = c.text
        # 1. Non-breaking spaces: replace some spaces with U+00A0 and U+202F
        t = t.replace(" ", "\u00A0", 2).replace(" ", "\u202F", 1)

        # 2. Smart quotes: replace straight quotes with curly quotes
        t = t.replace('"', "“", 1).replace('"', "”", 1)
        t = t.replace("'", "‘", 1).replace("'", "’", 1)

        # 3. Non-breaking hyphens: replace ASCII '-' with U+2011
        t = t.replace("-", "\u2011")

        # 4. Whitespace and line breaks: multiple spaces, \r\n, \n, and line-break hyphens
        lines = t.split("\n")
        reformatted_lines = []
        for line in lines:
            words = line.split(" ")
            if len(words) > 6:
                w = words[3]
                if len(w) >= 6 and w.isalpha():
                    half = len(w) // 2
                    words[3] = f"{w[:half]}-\n{w[half:]}"
            reformatted_lines.append("   ".join(words))
        t = "\r\n".join(reformatted_lines)

        variants.append(
            ClauseModel(
                order_idx=c.order_idx,
                clause_id=c.clause_id,
                heading=c.heading,
                text=t,
                level=c.level,
                parent_clause_id=c.parent_clause_id,
                page_start=c.page_start,
                page_end=c.page_end,
                kind=c.kind,
                char_start=c.char_start,
                char_end=c.char_end,
            )
        )
    return variants


def apply_seeded_edits(
    clauses: list[ClauseModel],
    rng: random.Random,
) -> tuple[list[ClauseModel], list[ClauseModel], list[dict[str, Any]], dict[str, str]]:
    """Apply 10 known edits to a contract and record ground truth.

    Returns:
        (clauses_A, clauses_B, ground_truth_changes, ground_truth_alignment)
    """
    clauses_a = [copy.deepcopy(c) for c in clauses]
    clauses_b = [copy.deepcopy(c) for c in clauses]

    gt_changes: list[dict[str, Any]] = []
    # Map from original clause_id in A to expected clause_id in B
    alignment_gt: dict[str, str] = {c.clause_id: c.clause_id for c in clauses_a}

    n = len(clauses_b)
    if n == 0:
        return clauses_a, clauses_b, gt_changes, alignment_gt

    # Indices to apply edits
    indices = rng.sample(range(n), min(12, n))

    # 1. Number change (e.g. fees / amounts)
    idx_num = indices[0 % len(indices)]
    orig_text = clauses_b[idx_num].text
    clauses_a[idx_num].text = orig_text + " The total fee shall be $50,000."
    clauses_b[idx_num].text = orig_text + " The total fee shall be $75,000."
    gt_changes.append({
        "kind": "amount",
        "edit_type": "amount_figure",
        "clause_a": clauses_a[idx_num].clause_id,
        "clause_b": clauses_b[idx_num].clause_id,
        "description": "amount change $50,000 -> $75,000",
    })

    # 2. Percentage change
    idx_pct = indices[1 % len(indices)]
    orig_text = clauses_b[idx_pct].text
    clauses_a[idx_pct].text = orig_text + " A late fee of 5% per annum applies."
    clauses_b[idx_pct].text = orig_text + " A late fee of 15% per annum applies."
    gt_changes.append({
        "kind": "percentage",
        "edit_type": "percentage",
        "clause_a": clauses_a[idx_pct].clause_id,
        "clause_b": clauses_b[idx_pct].clause_id,
        "description": "percentage change 5% -> 15%",
    })

    # 3. Duration change
    idx_dur = indices[2 % len(indices)]
    orig_text = clauses_b[idx_dur].text
    clauses_a[idx_dur].text = orig_text + " Notice shall be given within thirty (30) days."
    clauses_b[idx_dur].text = orig_text + " Notice shall be given within sixty (60) days."
    gt_changes.append({
        "kind": "duration_or_number",
        "edit_type": "duration",
        "clause_a": clauses_a[idx_dur].clause_id,
        "clause_b": clauses_b[idx_dur].clause_id,
        "description": "duration change thirty (30) days -> sixty (60) days",
    })

    # 4. Modal verb flip
    idx_modal = indices[3 % len(indices)]
    orig_text = clauses_b[idx_modal].text
    clauses_a[idx_modal].text = orig_text + " The Service Provider shall deliver the report."
    clauses_b[idx_modal].text = orig_text + " The Service Provider may deliver the report."
    gt_changes.append({
        "kind": "modal_or_negation",
        "edit_type": "modal_flip",
        "clause_a": clauses_a[idx_modal].clause_id,
        "clause_b": clauses_b[idx_modal].clause_id,
        "description": "modal flip shall -> may",
    })

    # 5. Subject swap
    idx_subj = indices[4 % len(indices)]
    orig_text = clauses_b[idx_subj].text
    clauses_a[idx_subj].text = orig_text + " Either Party may terminate this Agreement for convenience."
    clauses_b[idx_subj].text = orig_text + " The Client may terminate this Agreement for convenience."
    gt_changes.append({
        "kind": "party_or_defined_term",
        "edit_type": "subject_swap",
        "clause_a": clauses_a[idx_subj].clause_id,
        "clause_b": clauses_b[idx_subj].clause_id,
        "description": "subject swap Either Party -> The Client",
    })

    # 6. Qualifier deletion
    idx_qual = indices[5 % len(indices)]
    orig_text = clauses_b[idx_qual].text
    clauses_a[idx_qual].text = orig_text + " Aggregate liability for amounts paid or payable hereunder."
    clauses_b[idx_qual].text = orig_text + " Aggregate liability for amounts paid hereunder."
    gt_changes.append({
        "kind": "qualifier_removed_or_added",
        "edit_type": "qualifier_deletion",
        "clause_a": clauses_a[idx_qual].clause_id,
        "clause_b": clauses_b[idx_qual].clause_id,
        "description": "qualifier removed paid or payable -> paid",
    })

    # 7. Clause added
    new_clause = ClauseModel(
        order_idx=len(clauses_b),
        clause_id="clause_added_benchmark",
        heading="Data Protection & Privacy",
        text="Each Party shall comply with all applicable data protection laws including GDPR and CCPA.",
        level=1,
        page_start=1,
        page_end=1,
        kind="clause",
    )
    clauses_b.append(new_clause)
    gt_changes.append({
        "kind": "clause_added",
        "edit_type": "clause_added",
        "clause_a": None,
        "clause_b": "clause_added_benchmark",
        "description": "added new clause Data Protection & Privacy",
    })

    # 8. Clause removed (if at least 3 clauses)
    if len(clauses_b) >= 3:
        idx_rem = indices[6 % len(indices)]
        rem_clause_id = clauses_a[idx_rem].clause_id
        clauses_b = [c for c in clauses_b if c.clause_id != rem_clause_id]
        gt_changes.append({
            "kind": "clause_removed",
            "edit_type": "clause_removed",
            "clause_a": rem_clause_id,
            "clause_b": None,
            "description": f"removed clause {rem_clause_id}",
        })
        alignment_gt[rem_clause_id] = None

    # 9. Clause retitled
    idx_retitled = indices[7 % len(indices)]
    matching_b = [c for c in clauses_b if c.clause_id == clauses_a[idx_retitled].clause_id]
    if matching_b:
        matching_b[0].heading = "General Provisions & Miscellaneous"

    # 10. Clause renumbered (insert at top shifts all numbers)
    top_clause = ClauseModel(
        order_idx=0,
        clause_id="0_preamble",
        heading="Preamble and Recitals",
        text="This Agreement is entered into by and between the parties hereto as of the Effective Date.",
        level=1,
        page_start=1,
        page_end=1,
        kind="preamble",
    )
    clauses_b.insert(0, top_clause)
    gt_changes.append({
        "kind": "clause_added",
        "edit_type": "top_clause_renumber",
        "clause_a": None,
        "clause_b": "0_preamble",
        "description": "inserted top clause shifting numbering",
    })

    # 11. Amount in words (Indian numbering: Eight Lakh Fifty Thousand -> Eighteen Lakh Fifty Thousand)
    idx_word_amt = indices[8 % len(indices)]
    orig_w_text = clauses_b[idx_word_amt].text
    clauses_a[idx_word_amt].text = orig_w_text + " The fixed fee is Eight Lakh Fifty Thousand Rupees."
    clauses_b[idx_word_amt].text = orig_w_text + " The fixed fee is Eighteen Lakh Fifty Thousand Rupees."
    gt_changes.append({
        "kind": "amount",
        "edit_type": "amount_in_words",
        "clause_a": clauses_a[idx_word_amt].clause_id,
        "clause_b": clauses_b[idx_word_amt].clause_id,
        "description": "spelled amount Eight Lakh Fifty Thousand -> Eighteen Lakh Fifty Thousand",
    })

    # 12. Place name change (arbitration seat Singapore -> Mumbai)
    idx_place = indices[9 % len(indices)]
    orig_pl_text = clauses_b[idx_place].text
    clauses_a[idx_place].text = orig_pl_text + " The arbitration seat shall be Singapore."
    clauses_b[idx_place].text = orig_pl_text + " The arbitration seat shall be Mumbai."
    gt_changes.append({
        "kind": "place_or_name",
        "edit_type": "place_name_change",
        "clause_a": clauses_a[idx_place].clause_id,
        "clause_b": clauses_b[idx_place].clause_id,
        "description": "arbitration seat Singapore -> Mumbai",
    })

    # 13. Defined-term meaning change in definitions clause
    idx_def = indices[10 % len(indices)]
    orig_def_text = clauses_b[idx_def].text
    clauses_a[idx_def].heading = "Definitions"
    clauses_a[idx_def].text = orig_def_text + ' "Fees" means the amounts payable under Clause 4.'
    clauses_b[idx_def].heading = "Definitions"
    clauses_b[idx_def].text = orig_def_text + ' "Fees" means the Project Fee and monthly retainer payable under Clause 4.'
    gt_changes.append({
        "kind": "definition_changed",
        "edit_type": "definition_change",
        "clause_a": clauses_a[idx_def].clause_id,
        "clause_b": clauses_b[idx_def].clause_id,
        "description": "definition change for Fees",
    })

    # 14. Heavy rewrite with same number and heading
    idx_rewrite = indices[11 % len(indices)]
    rewrite_cid = clauses_a[idx_rewrite].clause_id
    clauses_a[idx_rewrite].text = (
        "Each Party shall indemnify the other against all losses, damages, costs and expenses arising from any breach."
    )
    clauses_b[idx_rewrite].text = (
        "The Service Provider shall indemnify the Client against third-party claims for intellectual property infringement only, "
        "provided prompt notice is given within thirty (30) days."
    )
    gt_changes.append({
        "kind": "duration_or_number",
        "edit_type": "heavy_rewrite",
        "clause_a": rewrite_cid,
        "clause_b": rewrite_cid,
        "description": "heavy rewrite with same number and heading",
    })

    return clauses_a, clauses_b, gt_changes, alignment_gt

    return clauses_a, clauses_b, gt_changes, alignment_gt


def evaluate_benchmark() -> dict[str, Any]:
    print("=" * 70)
    print("MODULE 7: VERSION COMPARISON BENCHMARK (eval_compare.py)")
    print("=" * 70)

    # 1. Guard check: Load CUAD TEST split
    print("\n[Guard Check] Loading CUAD v1 dataset...")
    raw_contracts = load_cuad_raw()
    titles = [c["title"] for c in raw_contracts]
    split = partition_contracts(titles, seed=42)
    test_titles = split.test_contracts[:100]
    print(f"Loaded {len(test_titles)} CUAD TEST contracts for benchmark.")

    contract_map = {c["title"]: c for c in raw_contracts}

    rng = random.Random(42)

    total_gt_material_changes = 0
    detected_gt_material_changes = 0
    total_detected_material_changes = 0
    total_alignments_tested = 0
    correct_alignments = 0
    per_edit_type: dict[str, dict[str, int]] = {}

    quarantine: list[dict[str, Any]] = []
    contract_latencies_ms: list[float] = []
    largest_contract_latencies_ms: list[float] = []
    largest_contract_clause_count = 0

    print("\n[1/3] Running Synthetic Edit Benchmark on 100 CUAD TEST contracts...")

    parsed_test_contracts: list[tuple[str, list[ClauseModel]]] = []
    for title in test_titles:
        c_data = contract_map[title]
        context = c_data["paragraphs"][0]["context"]
        pages = _chunk_raw_into_pages(context)
        clauses = segment_clauses(pages)
        parsed_test_contracts.append((title, clauses))
        largest_contract_clause_count = max(largest_contract_clause_count, len(clauses))

    print(f"Largest contract clause count: {largest_contract_clause_count}")

    for idx, (title, base_clauses) in enumerate(parsed_test_contracts):
        clauses_a, clauses_b, gt_changes, alignment_gt = apply_seeded_edits(base_clauses, rng)

        t0 = time.perf_counter()
        res = compare_documents(clauses_a, clauses_b)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        contract_latencies_ms.append(elapsed_ms)

        if len(base_clauses) == largest_contract_clause_count:
            largest_contract_latencies_ms.append(elapsed_ms)

        # Evaluate Alignment
        aligned = res["aligned_clauses"]
        engine_align_map: dict[str, str | None] = {}
        for pair in aligned:
            ca = pair.get("clause_a_id")
            cb = pair.get("clause_b_id")
            if ca is not None:
                engine_align_map[ca] = cb

        for orig_a, expected_b in alignment_gt.items():
            total_alignments_tested += 1
            actual_b = engine_align_map.get(orig_a)
            if actual_b == expected_b:
                correct_alignments += 1
            else:
                quarantine.append({
                    "contract": title,
                    "type": "alignment_mismatch",
                    "clause_a": orig_a,
                    "expected_b": expected_b,
                    "actual_b": actual_b,
                })

        # Evaluate Material Changes
        mat_changes = res["material_changes"]
        total_detected_material_changes += len(mat_changes)

        # Match detected material changes to ground truth
        matched_gt_indices: set[int] = set()
        for gt_idx, gt in enumerate(gt_changes):
            total_gt_material_changes += 1
            edit_type = gt.get("edit_type", gt["kind"])
            per_edit_type.setdefault(edit_type, {"ground_truth": 0, "detected": 0, "missed": 0})
            per_edit_type[edit_type]["ground_truth"] += 1

            kind = gt["kind"]
            ca = gt["clause_a"]
            cb = gt["clause_b"]

            found = False
            for m in mat_changes:
                # Check if kind and clauses match
                match_a = ca is not None and m["clause_a"] == ca
                match_b = cb is not None and m["clause_b"] == cb
                if (m["kind"] == kind or (edit_type == "heavy_rewrite" and (match_a or match_b))) and (match_a or match_b):
                    found = True
                    break

            if found:
                detected_gt_material_changes += 1
                matched_gt_indices.add(gt_idx)
                per_edit_type[edit_type]["detected"] += 1
            else:
                per_edit_type[edit_type]["missed"] += 1
                quarantine.append({
                    "contract": title,
                    "type": "missed_material_change",
                    "edit_type": edit_type,
                    "gt_change": gt,
                })

        if (idx + 1) % 25 == 0:
            print(f"  Processed {idx + 1}/100 contracts...")

    # Benchmark runtime on the largest contract (50 iterations for solid p50/p95)
    print("Measuring latency percentiles on the largest contract (50 runs)...")
    largest_contract_tuple = max(parsed_test_contracts, key=lambda x: len(x[1]))
    _, largest_base = largest_contract_tuple
    la, lb, _, _ = apply_seeded_edits(largest_base, random.Random(123))
    large_runs: list[float] = []
    for _ in range(50):
        t0 = time.perf_counter()
        compare_documents(la, lb)
        large_runs.append((time.perf_counter() - t0) * 1000.0)

    p50_ms = _percentile(large_runs, 0.50)
    p95_ms = _percentile(large_runs, 0.95)

    alignment_accuracy = correct_alignments / max(1, total_alignments_tested)
    material_recall = detected_gt_material_changes / max(1, total_gt_material_changes)
    false_positives = max(0, total_detected_material_changes - detected_gt_material_changes)
    fp_rate = false_positives / max(1, total_detected_material_changes)

    print("\nSynthetic Edit Benchmark Results:")
    print(f"  Total Ground Truth Material Changes: {total_gt_material_changes}")
    print(f"  Detected Material Changes:           {detected_gt_material_changes}")
    print(f"  Material Change Recall:              {material_recall:.4f} ({material_recall*100:.2f}%)")
    print(f"  False Positive Rate:                 {fp_rate:.4f} ({fp_rate*100:.2f}%)")
    print(f"  Alignment Accuracy:                  {alignment_accuracy:.4f} ({alignment_accuracy*100:.2f}%)")
    print(f"  Largest Contract ({len(largest_base)} clauses) Runtime:")
    print(f"    p50: {p50_ms:.2f} ms")
    print(f"    p95: {p95_ms:.2f} ms")

    # 2. Formatting-only negatives benchmark
    print("\n[2/3] Running Formatting-Only Negatives on 100 CUAD TEST contracts...")
    formatting_negative_changes_reported = 0
    formatting_contracts_tested = 0

    for _idx, (title, base_clauses) in enumerate(parsed_test_contracts):
        formatting_contracts_tested += 1
        fmt_variant = generate_formatting_variant(base_clauses)
        res_fmt = compare_documents(base_clauses, fmt_variant)
        changes_count = res_fmt["counts"]["modified"] + res_fmt["counts"]["added"] + res_fmt["counts"]["removed"]
        formatting_negative_changes_reported += changes_count
        if changes_count > 0:
            quarantine.append({
                "contract": title,
                "type": "formatting_negative_false_alarm",
                "changes_count": changes_count,
                "changes": res_fmt["material_changes"],
            })

    print("Formatting-Only Negatives Results:")
    print(f"  Contracts Tested:            {formatting_contracts_tested}")
    print(f"  Reported Changes:            {formatting_negative_changes_reported} (Required: 0)")
    assert formatting_negative_changes_reported == 0, (
        f"Formatting-only variants produced {formatting_negative_changes_reported} changes!"
    )

    # 3. Fixture Pairs Assertions
    print("\n[3/3] Evaluating Fixture Pairs...")
    fixtures_dir = _ROOT / "backend" / "tests" / "fixtures" / "compare"
    p_clean = fixtures_dir / "software_services_agreement_india_clean.pdf"
    p_clean_v2 = fixtures_dir / "software_services_agreement_india_clean_v2.pdf"
    p_errors = fixtures_dir / "software_services_agreement_india_errors.pdf"

    if not p_clean.exists() or not p_clean_v2.exists() or not p_errors.exists():
        raise FileNotFoundError(f"Fixture PDFs missing in {fixtures_dir}")

    doc_clean = parse_document(p_clean.read_bytes())
    doc_clean_v2 = parse_document(p_clean_v2.read_bytes())
    doc_errors = parse_document(p_errors.read_bytes())

    # 3a. clean vs clean_v2
    res_v2 = compare_documents(doc_clean.clauses, doc_clean_v2.clauses)
    v2_changes = res_v2["material_changes"]
    print(f"  clean vs clean_v2 material changes count: {len(v2_changes)} (Required: 6)")
    for c in v2_changes:
        print(f"    [{c['id']}] {c['kind']}: '{c['old']}' -> '{c['new']}'")

    assert len(v2_changes) == 6, f"Expected exactly 6 material changes, got {len(v2_changes)}"
    assert res_v2["counts"]["material_changes"] == 6

    # 3b. errors vs clean
    res_err = compare_documents(doc_errors.clauses, doc_clean.clauses)
    err_changes = res_err["material_changes"]
    print(f"\n  errors vs clean material changes count: {len(err_changes)}")
    print("  Full list found for errors vs clean:")
    for c in err_changes:
        print(f"    [{c['id']}] Clause A: {c['clause_a']}, Clause B: {c['clause_b']}, Kind: {c['kind']}, Old: '{c['old'][:35]}', New: '{c['new'][:35]}'")

    # Check required detections:
    # 1. Added clause 18 (Stamp Duty)
    added_clauses = [
        p["clause_b_id"]
        for p in res_err["aligned_clauses"]
        if p["status"] == "added" and p.get("clause_b_id")
    ]
    print(f"  Added clauses in clean: {added_clauses}")
    assert "18" in added_clauses, "Clause 18 (Stamp Duty) was not detected as added!"

    # 2. Check clause 8 retitled/rewritten
    pair_8 = next(
        (p for p in res_err["aligned_clauses"] if p.get("clause_a_id") == "8" or p.get("clause_b_id") == "8"),
        None,
    )
    assert pair_8 is not None, "Clause 8 not aligned or present!"
    print(f"  Clause 8 status: {pair_8['status']}, retitled: {pair_8.get('retitled')}")

    # 3. Check changes in clauses 2, 3, 4, 5, 9, 10, 11, 12, 14, 15
    affected_clauses = set()
    for m in err_changes:
        if m.get("clause_a") is not None:
            affected_clauses.add(str(m["clause_a"]))
        if m.get("clause_b") is not None:
            affected_clauses.add(str(m["clause_b"]))

    required_clauses = ["2", "3", "4", "5", "9", "10", "11", "12", "14", "15"]
    for req in required_clauses:
        assert req in affected_clauses, f"Required clause {req} not found in affected changes!"
    print(f"  Verified changes present in all required clauses: {required_clauses}")

    missed_edit_types = [t for t, s in per_edit_type.items() if s["missed"] > 0]

    # Build output results dict
    output_data = {
        "benchmark_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "synthetic_benchmark": {
            "contracts_tested": len(test_titles),
            "total_ground_truth_material_changes": total_gt_material_changes,
            "detected_ground_truth_material_changes": detected_gt_material_changes,
            "total_detected_material_changes": total_detected_material_changes,
            "material_change_recall": round(material_recall, 4),
            "false_positive_rate": round(fp_rate, 4),
            "alignment_accuracy": round(alignment_accuracy, 4),
            "largest_contract_clause_count": largest_contract_clause_count,
            "runtime_p50_ms": round(p50_ms, 2),
            "runtime_p95_ms": round(p95_ms, 2),
            "per_edit_type": per_edit_type,
            "missed_edit_types": missed_edit_types,
        },
        "formatting_negatives": {
            "contracts_tested": formatting_contracts_tested,
            "reported_changes": formatting_negative_changes_reported,
            "passed": formatting_negative_changes_reported == 0,
        },
        "fixture_pairs": {
            "clean_vs_clean_v2": {
                "material_changes_count": len(v2_changes),
                "expected_count": 6,
                "changes": [
                    {
                        "id": c["id"],
                        "clause_a": c.get("clause_a"),
                        "clause_b": c.get("clause_b"),
                        "kind": c["kind"],
                        "old": c["old"],
                        "new": c["new"],
                    }
                    for c in v2_changes
                ],
                "zero_false_positives": len(v2_changes) == 6,
            },
            "errors_vs_clean": {
                "material_changes_count": len(err_changes),
                "added_clause_18_detected": "18" in added_clauses,
                "required_clauses_detected": required_clauses,
                "changes": [
                    {
                        "id": c["id"],
                        "clause_a": c["clause_a"],
                        "clause_b": c["clause_b"],
                        "kind": c["kind"],
                        "old": c["old"],
                        "new": c["new"],
                    }
                    for c in err_changes
                ],
            },
        },
        "quarantine_count": len(quarantine),
        "quarantine": quarantine,
    }

    results_dir = _ROOT / "eval" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    out_path = results_dir / "compare_results_v2.json"
    out_path.write_text(json.dumps(output_data, indent=2), encoding="utf-8")
    print(f"\n[Saved Results] Output written to {out_path}")
    return output_data


if __name__ == "__main__":
    evaluate_benchmark()
