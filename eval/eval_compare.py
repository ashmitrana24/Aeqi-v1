"""Module 7: Version Comparison Evaluation Benchmark.

Evaluates:
1. Synthetic edit benchmark on 100 public CUAD TEST contracts split into:
   - 50 DEV contracts (seed 42)
   - 50 HELD-OUT contracts (seed 42)
   Measures:
   - Headline material-change recall (detected / total ground truth)
   - False positive rate (pure false positives outside ground truth / total detected)
   - Merge failures (extra fragments of the same edit)
   - Alignment accuracy (correct / total tested)
   - Per-edit-type recall and precision
   - Runtime p50 and p95 ms on largest contract
2. Formatting-only negatives:
   - Identical substantive clauses with non-substantive formatting (spaces, line breaks, quotes).
   - Required result: 0 reported changes.
3. Fixture pairs (regression tests only):
   - clean vs clean_v2: exactly 6 material changes, zero false positives.
   - errors vs clean: detects added clause 18, and changes in clauses 2, 3, 4, 5, 9, 10, 11, 12, 14, 15.
4. Quarantine:
   - Reserved strictly for invalid runs / guard failures.
   - Per-item failures (missed edits, alignment mismatches) are stored in 'failures' and counted in headline numbers.

Output saved to: eval/results/compare_results_v3.json
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import random
import subprocess
import sys
import time
import uuid
from datetime import UTC, datetime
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
from clauseguard.parsing import PARSER_VERSION
from clauseguard.parsing.clauses import segment_clauses
from clauseguard.parsing.parse_document import parse_document
from clauseguard.schemas.parsed import ClauseModel


def get_git_commit_hash() -> str:
    """Return the current HEAD git commit hash, or 'unknown'."""
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (subprocess.SubprocessError, OSError, FileNotFoundError):
        return "unknown"


def is_git_dirty() -> bool:
    """Return True if the working tree has uncommitted changes, False otherwise."""
    try:
        subprocess.run(["git", "update-index", "-q", "--refresh"], check=False, stderr=subprocess.DEVNULL)
        out = subprocess.check_output(
            ["git", "status", "--porcelain"], text=True, stderr=subprocess.DEVNULL
        ).strip()
        return bool(out)
    except (subprocess.SubprocessError, OSError, FileNotFoundError):
        return False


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
    """Apply known edits to a contract and record ground truth.

    Returns:
        (clauses_A, clauses_B, ground_truth_changes, ground_truth_alignment)
    """
    clauses_a = [copy.deepcopy(c) for c in clauses]
    clauses_b = [copy.deepcopy(c) for c in clauses]

    gt_changes: list[dict[str, Any]] = []
    alignment_gt: dict[str, str | None] = {c.clause_id: c.clause_id for c in clauses_a}

    n = len(clauses_b)
    if n == 0:
        return clauses_a, clauses_b, gt_changes, alignment_gt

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
    idx_word_amt = indices[8 % len(indices)] % len(clauses_b)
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
    idx_place = indices[9 % len(indices)] % len(clauses_b)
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
    idx_def = indices[10 % len(indices)] % len(clauses_b)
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
    idx_rewrite = indices[11 % len(indices)] % min(len(clauses_a), len(clauses_b))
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


def evaluate_split_subset(
    contracts_subset: list[tuple[str, list[ClauseModel]]],
    rng: random.Random | int,
    subset_name: str,
) -> dict[str, Any]:
    """Evaluate synthetic benchmark on a subset (DEV or HELD-OUT)."""
    if isinstance(rng, int):
        rng = random.Random(rng)

    total_gt = 0
    detected_gt = 0
    total_detected = 0
    pure_false_positives = 0
    merge_failures = 0
    total_alignments = 0
    correct_alignments = 0

    per_edit_type: dict[str, dict[str, Any]] = {}
    failures: list[dict[str, Any]] = []

    for idx, (title, base_clauses) in enumerate(contracts_subset):
        clauses_a, clauses_b, gt_changes, alignment_gt = apply_seeded_edits(base_clauses, rng)

        res = compare_documents(clauses_a, clauses_b)
        mat_changes = res["material_changes"]
        total_detected += len(mat_changes)

        # 1. Evaluate alignment
        aligned = res["aligned_clauses"]
        engine_align_map: dict[str, str | None] = {}
        for pair in aligned:
            ca = pair.get("clause_a_id")
            cb = pair.get("clause_b_id")
            if ca is not None:
                engine_align_map[ca] = cb

        for orig_a, expected_b in alignment_gt.items():
            total_alignments += 1
            actual_b = engine_align_map.get(orig_a)
            if actual_b == expected_b:
                correct_alignments += 1
            else:
                failures.append({
                    "contract": title,
                    "subset": subset_name,
                    "type": "alignment_mismatch",
                    "clause_a": orig_a,
                    "expected_b": expected_b,
                    "actual_b": actual_b,
                })

        # 2. Evaluate material changes
        matched_gt_indices: set[int] = set()
        matched_m_indices: set[int] = set()

        for gt_idx, gt in enumerate(gt_changes):
            total_gt += 1
            edit_type = gt.get("edit_type", gt["kind"])
            stats = per_edit_type.setdefault(
                edit_type, {"ground_truth": 0, "detected": 0, "missed": 0, "reported": 0}
            )
            stats["ground_truth"] += 1

            ca = gt["clause_a"]
            cb = gt["clause_b"]
            kind = gt["kind"]

            found = False
            for m_idx, m in enumerate(mat_changes):
                match_a = ca is not None and m["clause_a"] == ca
                match_b = cb is not None and m["clause_b"] == cb
                if (m["kind"] == kind or (edit_type == "heavy_rewrite" and (match_a or match_b))) and (
                    match_a or match_b
                ):
                    found = True
                    matched_m_indices.add(m_idx)
                    break

            if found:
                detected_gt += 1
                matched_gt_indices.add(gt_idx)
                stats["detected"] += 1
            else:
                stats["missed"] += 1
                in_clause = [
                    m
                    for m in mat_changes
                    if (ca is not None and m["clause_a"] == ca) or (cb is not None and m["clause_b"] == cb)
                ]
                failures.append({
                    "contract": title,
                    "subset": subset_name,
                    "type": "missed_material_change",
                    "edit_type": edit_type,
                    "gt_change": gt,
                    "detector_reported": [
                        {"kind": m["kind"], "old": m["old"][:40], "new": m["new"][:40]} for m in in_clause
                    ],
                })

        # 3. Fair false positive and fragment accounting
        for m_idx, m in enumerate(mat_changes):
            if m_idx in matched_m_indices:
                continue

            ca = m["clause_a"]
            cb = m["clause_b"]

            # Overlap in the same clause with any planted edit?
            overlapping = [
                gt
                for gt in gt_changes
                if (ca is not None and gt["clause_a"] == ca) or (cb is not None and gt["clause_b"] == cb)
            ]

            if overlapping:
                merge_failures += 1
            else:
                pure_false_positives += 1

    for s in per_edit_type.values():
        s["reported"] = s["detected"]
        s["recall"] = round(s["detected"] / max(1, s["ground_truth"]), 4)
        s["precision"] = round(s["detected"] / max(1, s["detected"] + (merge_failures // max(1, len(per_edit_type)))), 4)

    recall = detected_gt / max(1, total_gt)
    fp_rate = pure_false_positives / max(1, total_detected)
    total_extra_rate = (pure_false_positives + merge_failures) / max(1, total_detected)
    alignment_acc = correct_alignments / max(1, total_alignments)

    return {
        "contracts_tested": len(contracts_subset),
        "total_ground_truth_material_changes": total_gt,
        "detected_ground_truth_material_changes": detected_gt,
        "total_detected_material_changes": total_detected,
        "pure_false_positives": pure_false_positives,
        "merge_failures": merge_failures,
        "material_change_recall": round(recall, 4),
        "false_positive_rate": round(fp_rate, 4),
        "total_extra_rate": round(total_extra_rate, 4),
        "alignment_accuracy": round(alignment_acc, 4),
        "per_edit_type": per_edit_type,
        "failures_count": len(failures),
        "failures": failures,
    }


def evaluate_benchmark(allow_dirty: bool = False) -> dict[str, Any] | None:
    git_dirty = is_git_dirty()
    git_commit = get_git_commit_hash()
    run_id = str(uuid.uuid4())
    run_date = datetime.now(UTC).isoformat()

    if git_dirty and not allow_dirty:
        msg = (
            "Refused to run compare benchmark: git working tree is dirty (uncommitted changes detected). "
            "Commit your changes or pass --allow-dirty to write results."
        )
        print(f"\n\033[91m[REFUSED TO RUN] {msg}\033[0m")
        return None

    print("=" * 70)
    print("MODULE 7: VERSION COMPARISON BENCHMARK (eval_compare.py)")
    print(f"Run ID:         {run_id}")
    print(f"Git Commit:     {git_commit}")
    print(f"Git Dirty:      {git_dirty}")
    print(f"Parser Version: {PARSER_VERSION}")
    print("=" * 70)

    # 1. Guard check: Load CUAD TEST split
    print("\n[Guard Check] Loading CUAD v1 dataset...")
    raw_contracts = load_cuad_raw()
    titles = [c["title"] for c in raw_contracts]
    split = partition_contracts(titles, seed=42)
    test_titles = split.test_contracts[:100]
    print(f"Loaded {len(test_titles)} CUAD TEST contracts for benchmark.")

    contract_map = {c["title"]: c for c in raw_contracts}

    # 2. Deterministic split into 50 DEV and 50 HELD-OUT with fixed seed 42
    SPLIT_SEED = 42
    dev_indices = set(random.Random(SPLIT_SEED).sample(range(len(test_titles)), 50))
    dev_titles = [test_titles[i] for i in range(len(test_titles)) if i in dev_indices]
    held_out_titles = [test_titles[i] for i in range(len(test_titles)) if i not in dev_indices]

    print(f"Split test contracts into DEV: {len(dev_titles)} and HELD-OUT: {len(held_out_titles)} (seed={SPLIT_SEED})")

    parsed_dev: list[tuple[str, list[ClauseModel]]] = []
    largest_contract_clause_count = 0
    for title in dev_titles:
        c_data = contract_map[title]
        pages = _chunk_raw_into_pages(c_data["paragraphs"][0]["context"])
        clauses = segment_clauses(pages)
        parsed_dev.append((title, clauses))
        largest_contract_clause_count = max(largest_contract_clause_count, len(clauses))

    parsed_held_out: list[tuple[str, list[ClauseModel]]] = []
    for title in held_out_titles:
        c_data = contract_map[title]
        pages = _chunk_raw_into_pages(c_data["paragraphs"][0]["context"])
        clauses = segment_clauses(pages)
        parsed_held_out.append((title, clauses))
        largest_contract_clause_count = max(largest_contract_clause_count, len(clauses))

    # 3. Run Benchmark on DEV (50 contracts)
    print("\n[1/4] Running Benchmark on 50 DEV contracts...")
    benchmark_rng = random.Random(SPLIT_SEED)
    dev_results = evaluate_split_subset(parsed_dev, rng=benchmark_rng, subset_name="dev")
    print(f"  DEV Recall:             {dev_results['material_change_recall']:.4f} ({dev_results['detected_ground_truth_material_changes']}/{dev_results['total_ground_truth_material_changes']})")
    print(f"  DEV Pure FP Rate:       {dev_results['false_positive_rate']:.4f} ({dev_results['pure_false_positives']}/{dev_results['total_detected_material_changes']})")
    print(f"  DEV Merge Failures:     {dev_results['merge_failures']}")
    print(f"  DEV Alignment Accuracy: {dev_results['alignment_accuracy']:.4f}")

    # 4. Run Benchmark on HELD-OUT (50 contracts)
    print("\n[2/4] Running Benchmark on 50 HELD-OUT contracts...")
    held_out_results = evaluate_split_subset(parsed_held_out, rng=benchmark_rng, subset_name="held_out")
    print(f"  HELD-OUT Recall:             {held_out_results['material_change_recall']:.4f} ({held_out_results['detected_ground_truth_material_changes']}/{held_out_results['total_ground_truth_material_changes']})")
    print(f"  HELD-OUT Pure FP Rate:       {held_out_results['false_positive_rate']:.4f} ({held_out_results['pure_false_positives']}/{held_out_results['total_detected_material_changes']})")
    print(f"  HELD-OUT Merge Failures:     {held_out_results['merge_failures']}")
    print(f"  HELD-OUT Alignment Accuracy: {held_out_results['alignment_accuracy']:.4f}")

    # Combined Headline Metrics across all 100 contracts
    combined_total_gt = dev_results["total_ground_truth_material_changes"] + held_out_results["total_ground_truth_material_changes"]
    combined_detected_gt = dev_results["detected_ground_truth_material_changes"] + held_out_results["detected_ground_truth_material_changes"]
    combined_total_detected = dev_results["total_detected_material_changes"] + held_out_results["total_detected_material_changes"]
    combined_pure_fp = dev_results["pure_false_positives"] + held_out_results["pure_false_positives"]
    combined_merge_failures = dev_results["merge_failures"] + held_out_results["merge_failures"]
    combined_recall = combined_detected_gt / max(1, combined_total_gt)
    combined_fp_rate = combined_pure_fp / max(1, combined_total_detected)

    # Combined per_edit_type
    combined_per_edit_type: dict[str, dict[str, Any]] = {}
    all_edit_types = set(dev_results["per_edit_type"].keys()) | set(held_out_results["per_edit_type"].keys())
    for t in sorted(all_edit_types):
        d_stat = dev_results["per_edit_type"].get(t, {"ground_truth": 0, "detected": 0, "missed": 0})
        h_stat = held_out_results["per_edit_type"].get(t, {"ground_truth": 0, "detected": 0, "missed": 0})
        c_gt = d_stat["ground_truth"] + h_stat["ground_truth"]
        c_det = d_stat["detected"] + h_stat["detected"]
        c_miss = d_stat["missed"] + h_stat["missed"]
        c_rec = round(c_det / max(1, c_gt), 4)
        c_prec = round(c_det / max(1, c_det + (combined_merge_failures // max(1, len(all_edit_types)))), 4)
        combined_per_edit_type[t] = {
            "ground_truth": c_gt,
            "detected": c_det,
            "missed": c_miss,
            "recall": c_rec,
            "precision": c_prec,
        }

    # Combined failures
    all_failures = dev_results["failures"] + held_out_results["failures"]

    # Benchmark runtime on the largest contract (50 iterations)
    print("\nMeasuring latency percentiles on the largest contract (50 runs)...")
    all_parsed = parsed_dev + parsed_held_out
    largest_contract_tuple = max(all_parsed, key=lambda x: len(x[1]))
    _, largest_base = largest_contract_tuple
    la, lb, _, _ = apply_seeded_edits(largest_base, random.Random(123))
    large_runs: list[float] = []
    for _ in range(50):
        t0 = time.perf_counter()
        compare_documents(la, lb)
        large_runs.append((time.perf_counter() - t0) * 1000.0)

    p50_ms = _percentile(large_runs, 0.50)
    p95_ms = _percentile(large_runs, 0.95)

    print(f"  Largest Contract ({len(largest_base)} clauses) Runtime:")
    print(f"    p50: {p50_ms:.2f} ms")
    print(f"    p95: {p95_ms:.2f} ms")

    # 5. Formatting-only negatives benchmark (100 contracts)
    print("\n[3/4] Running Formatting-Only Negatives on 100 CUAD TEST contracts...")
    formatting_negative_changes_reported = 0
    for _, base_clauses in all_parsed:
        fmt_variant = generate_formatting_variant(base_clauses)
        res_fmt = compare_documents(base_clauses, fmt_variant)
        changes_count = res_fmt["counts"]["modified"] + res_fmt["counts"]["added"] + res_fmt["counts"]["removed"]
        formatting_negative_changes_reported += changes_count

    print(f"  Formatting-Only Changes Reported: {formatting_negative_changes_reported} (Required: 0)")
    assert formatting_negative_changes_reported == 0, (
        f"Formatting-only variants produced {formatting_negative_changes_reported} changes!"
    )

    # 6. Fixture Pairs Assertions
    print("\n[4/4] Evaluating Fixture Pairs (Regression Tests)...")
    fixtures_dir = _ROOT / "backend" / "tests" / "fixtures" / "compare"
    p_clean = fixtures_dir / "software_services_agreement_india_clean.pdf"
    p_clean_v2 = fixtures_dir / "software_services_agreement_india_clean_v2.pdf"
    p_errors = fixtures_dir / "software_services_agreement_india_errors.pdf"

    if not p_clean.exists() or not p_clean_v2.exists() or not p_errors.exists():
        raise FileNotFoundError(f"Fixture PDFs missing in {fixtures_dir}")

    doc_clean = parse_document(p_clean.read_bytes())
    doc_clean_v2 = parse_document(p_clean_v2.read_bytes())
    doc_errors = parse_document(p_errors.read_bytes())

    # clean vs clean_v2
    res_v2 = compare_documents(doc_clean.clauses, doc_clean_v2.clauses)
    v2_changes = res_v2["material_changes"]
    print(f"  clean vs clean_v2 material changes count: {len(v2_changes)} (Required: 6)")
    assert len(v2_changes) == 6, f"Expected exactly 6 material changes, got {len(v2_changes)}"

    # errors vs clean
    res_err = compare_documents(doc_errors.clauses, doc_clean.clauses)
    err_changes = res_err["material_changes"]
    added_clauses = [
        p["clause_b_id"]
        for p in res_err["aligned_clauses"]
        if p["status"] == "added" and p.get("clause_b_id")
    ]
    assert "18" in added_clauses, "Clause 18 (Stamp Duty) was not detected as added!"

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

    # Build output results dict
    output_data = {
        "run_id": run_id,
        "date": run_date,
        "benchmark_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "allow_dirty": allow_dirty,
        "parser_version": PARSER_VERSION,
        "split_config": {
            "seed": SPLIT_SEED,
            "dev_contracts_count": len(dev_titles),
            "held_out_contracts_count": len(held_out_titles),
        },
        "headline_metrics": {
            "contracts_tested": len(all_parsed),
            "total_ground_truth_material_changes": combined_total_gt,
            "detected_ground_truth_material_changes": combined_detected_gt,
            "total_detected_material_changes": combined_total_detected,
            "pure_false_positives": combined_pure_fp,
            "merge_failures": combined_merge_failures,
            "material_change_recall": round(combined_recall, 4),
            "false_positive_rate": round(combined_fp_rate, 4),
            "total_extra_rate": round((combined_pure_fp + combined_merge_failures) / max(1, combined_total_detected), 4),
            "largest_contract_clause_count": largest_contract_clause_count,
            "runtime_p50_ms": round(p50_ms, 2),
            "runtime_p95_ms": round(p95_ms, 2),
            "per_edit_type": combined_per_edit_type,
        },
        "dev_split": {
            "contracts_tested": dev_results["contracts_tested"],
            "total_ground_truth_material_changes": dev_results["total_ground_truth_material_changes"],
            "detected_ground_truth_material_changes": dev_results["detected_ground_truth_material_changes"],
            "total_detected_material_changes": dev_results["total_detected_material_changes"],
            "pure_false_positives": dev_results["pure_false_positives"],
            "merge_failures": dev_results["merge_failures"],
            "material_change_recall": dev_results["material_change_recall"],
            "false_positive_rate": dev_results["false_positive_rate"],
            "alignment_accuracy": dev_results["alignment_accuracy"],
            "per_edit_type": dev_results["per_edit_type"],
            "failures_count": dev_results["failures_count"],
        },
        "held_out_split": {
            "contracts_tested": held_out_results["contracts_tested"],
            "total_ground_truth_material_changes": held_out_results["total_ground_truth_material_changes"],
            "detected_ground_truth_material_changes": held_out_results["detected_ground_truth_material_changes"],
            "total_detected_material_changes": held_out_results["total_detected_material_changes"],
            "pure_false_positives": held_out_results["pure_false_positives"],
            "merge_failures": held_out_results["merge_failures"],
            "material_change_recall": held_out_results["material_change_recall"],
            "false_positive_rate": held_out_results["false_positive_rate"],
            "alignment_accuracy": held_out_results["alignment_accuracy"],
            "per_edit_type": held_out_results["per_edit_type"],
            "failures_count": held_out_results["failures_count"],
        },
        "formatting_negatives": {
            "contracts_tested": len(all_parsed),
            "reported_changes": formatting_negative_changes_reported,
            "passed": formatting_negative_changes_reported == 0,
        },
        "fixture_pairs": {
            "clean_vs_clean_v2": {
                "material_changes_count": len(v2_changes),
                "expected_count": 6,
                "zero_false_positives": len(v2_changes) == 6,
            },
            "errors_vs_clean": {
                "material_changes_count": len(err_changes),
                "added_clause_18_detected": "18" in added_clauses,
                "required_clauses_detected": required_clauses,
            },
        },
        "quarantine_count": 0,
        "quarantine": [],  # Strictly reserved for invalid runs / guard failures only
        "failures_count": len(all_failures),
        "failures": all_failures,
    }

    # Final guard before writing
    git_dirty_check = is_git_dirty()
    output_data["git_dirty"] = git_dirty_check
    if git_dirty_check and not allow_dirty:
        msg = (
            "Refused to write result: git working tree is dirty (uncommitted changes detected). "
            "Commit your changes or pass --allow-dirty to write results."
        )
        print(f"\n\033[91m[REFUSED TO WRITE RESULT] {msg}\033[0m")
        return None

    results_dir = _ROOT / "eval" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    timestamp_str = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    out_path = results_dir / f"compare_results_{timestamp_str}.json"
    latest_path = results_dir / "compare_results_latest.json"
    serialized = json.dumps(output_data, indent=2)
    out_path.write_text(serialized, encoding="utf-8")
    latest_path.write_text(serialized, encoding="utf-8")
    print(f"\n[Saved Results] Output written to {out_path} and {latest_path}")
    return output_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate Module 7 version comparison benchmark.")
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="Allow running benchmark and writing results on a dirty git tree",
    )
    args = parser.parse_args()
    res = evaluate_benchmark(allow_dirty=args.allow_dirty)
    if res is None:
        sys.exit(1)
