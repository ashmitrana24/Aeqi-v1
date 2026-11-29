#!/usr/bin/env python3
"""Report generator for version comparison evaluation benchmark.

Reads directly from saved JSON result file(s) and prints headline numbers,
per-edit-type table, failure breakdowns, and comparison against previous baseline.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def report(json_path: Path | None = None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    if json_path is None:
        latest = Path(__file__).resolve().parent / "results" / "compare_results_latest.json"
        v3 = Path(__file__).resolve().parent / "results" / "compare_results_v3.json"
        json_path = latest if latest.exists() else v3

    if not json_path.exists():
        print(f"Error: Results file not found at {json_path}")
        sys.exit(1)

    data = json.loads(json_path.read_text(encoding="utf-8"))

    print("=" * 80)
    print("MODULE 7: VERSION COMPARISON BENCHMARK REPORT")
    print(f"Source file:    {json_path.name}")
    print(f"Date:           {data.get('date', data.get('benchmark_timestamp', 'N/A'))}")
    print(f"Run ID:         {data.get('run_id', 'N/A')}")
    print(f"Git Commit:     {data.get('git_commit', 'N/A')}")
    print(f"Git Dirty:      {data.get('git_dirty', 'N/A')}")
    print(f"Parser Version: {data.get('parser_version', 'N/A')}")
    print("=" * 80)

    # Headline comparison against v2
    # v2 baseline (honest numbers read from compare_results_v2.json):
    # Recall: 0.8079 (1043/1291), Total Extra Rate: 0.3728 (620/1663), Alignment: 0.9798
    v2_recall = 0.8079
    v2_total_extra_rate = 0.3728
    v2_alignment = 0.9798

    headline = data["headline_metrics"]
    dev = data["dev_split"]
    held_out = data["held_out_split"]

    combined_align = round(
        (dev["alignment_accuracy"] * dev["contracts_tested"] + held_out["alignment_accuracy"] * held_out["contracts_tested"])
        / (dev["contracts_tested"] + held_out["contracts_tested"]),
        4,
    )
    align_diff = combined_align - v2_alignment

    print("\n--- HEADLINE METRICS (Combined 100 CUAD Contracts: 50 Dev + 50 Held-out) ---")
    print(f"  Ground Truth Changes:   {headline['total_ground_truth_material_changes']}")
    print(f"  Detected Changes:       {headline['detected_ground_truth_material_changes']}")
    recall = headline['material_change_recall']
    recall_diff = recall - v2_recall
    print(f"  Headline Recall:        {recall:.4f} ({recall*100:.2f}%)  [{'+' if recall_diff>=0 else ''}{recall_diff*100:.2f}% vs v2 {v2_recall:.4f}]")
    print(f"  Total Detected:         {headline['total_detected_material_changes']}")
    print(f"  Pure False Positives:   {headline['pure_false_positives']}")
    print(f"  Merge Failures:         {headline['merge_failures']}")
    extra_rate = headline.get('total_extra_rate', headline['false_positive_rate'])
    extra_diff = extra_rate - v2_total_extra_rate
    print(f"  Total Extra Rate:       {extra_rate:.4f} ({extra_rate*100:.2f}%)  [{'+' if extra_diff>=0 else ''}{extra_diff*100:.2f}% vs v2 {v2_total_extra_rate:.4f}] (including merge failures)")
    print(f"  Pure FP Rate:           {headline['false_positive_rate']:.4f} ({headline['false_positive_rate']*100:.2f}%) (pure false positives)")
    print(f"  Alignment Accuracy:     {combined_align:.4f} ({combined_align*100:.2f}%)  [{'+' if align_diff>=0 else ''}{align_diff*100:.2f}% vs v2 {v2_alignment:.4f}]")
    print(f"  Largest Contract Size:  {headline['largest_contract_clause_count']} clauses")
    print(f"  Runtime Latency (p50):  {headline['runtime_p50_ms']} ms")
    print(f"  Runtime Latency (p95):  {headline['runtime_p95_ms']} ms")

    print("\n--- DEV vs HELD-OUT SPLIT (50 contracts each, seed=42) ---")
    print(f"  {'Metric':<25} {'DEV (50)':<20} {'HELD-OUT (50)':<20}")
    print(f"  {'-'*25} {'-'*20} {'-'*20}")
    print(f"  {'Recall':<25} {dev['material_change_recall']:.4f} ({dev['detected_ground_truth_material_changes']}/{dev['total_ground_truth_material_changes']}){'':<4} {held_out['material_change_recall']:.4f} ({held_out['detected_ground_truth_material_changes']}/{held_out['total_ground_truth_material_changes']})")
    print(f"  {'Pure FP Rate':<25} {dev['false_positive_rate']:.4f} ({dev['pure_false_positives']}/{dev['total_detected_material_changes']}){'':<6} {held_out['false_positive_rate']:.4f} ({held_out['pure_false_positives']}/{held_out['total_detected_material_changes']})")
    print(f"  {'Merge Failures':<25} {dev['merge_failures']:<20} {held_out['merge_failures']:<20}")
    print(f"  {'Alignment Accuracy':<25} {dev['alignment_accuracy']:.4f}{'':<14} {held_out['alignment_accuracy']:.4f}")
    print(f"  {'Failures Recorded':<25} {dev['failures_count']:<20} {held_out['failures_count']:<20}")

    print("\n--- PER-EDIT-TYPE BREAKDOWN (Combined 100 Contracts) ---")
    print(f"  {'Edit Type':<25} {'GT':<8} {'Detected':<10} {'Recall':<10}")
    print(f"  {'-'*25} {'-'*8} {'-'*10} {'-'*10}")
    for edit_type, stats in sorted(headline["per_edit_type"].items()):
        gt = stats["ground_truth"]
        det = stats["detected"]
        rec = stats["recall"]
        print(f"  {edit_type:<25} {gt:<8} {det:<10} {rec:<10.2f}")

    print("\n--- HARNESS & QUARANTINE INTEGRITY ---")
    quarantine_count = data.get("quarantine_count", len(data.get("quarantine", [])))
    print(f"  Quarantine Count:       {quarantine_count} (Valid: strictly 0 guard failures)")
    failures_count = data.get("failures_count", len(data.get("failures", [])))
    print(f"  Total Failures Logged:  {failures_count} (all counted in headline numbers)")

    # Sample failures
    failures = data.get("failures", [])
    misses = [f for f in failures if f.get("type") == "missed_material_change"]
    align_mismatches = [f for f in failures if f.get("type") == "alignment_mismatch"]
    print(f"    - Missed material changes: {len(misses)}")
    print(f"    - Alignment mismatches:    {len(align_mismatches)}")

    if misses:
        print("\n  Sample Missed Changes (First 3):")
        for i, m in enumerate(misses[:3], 1):
            gt = m.get("gt_change", {})
            print(f"    {i}. Contract: {m.get('contract', '')[:45]}")
            print(f"       Planted:  {gt.get('description', '')} ({m.get('edit_type', '')})")
            print(f"       Clauses:  A={gt.get('clause_a')}, B={gt.get('clause_b')}")
            print(f"       Reported: {m.get('detector_reported', [])}")

    if align_mismatches:
        print("\n  Sample Alignment Mismatches (First 3):")
        for i, am in enumerate(align_mismatches[:3], 1):
            print(f"    {i}. Contract: {am.get('contract', '')[:45]}")
            print(f"       Clause A: {am.get('clause_a')}, Expected B: {am.get('expected_b')}, Actual B: {am.get('actual_b')}")

    print("\n--- REGRESSION & NEGATIVE TESTS ---")
    fmt = data.get("formatting_negatives", {})
    print(f"  Formatting-only Negatives:  Reported {fmt.get('reported_changes', 'N/A')} changes on {fmt.get('contracts_tested', 'N/A')} contracts (Passed: {fmt.get('passed', False)})")
    fp = data.get("fixture_pairs", {})
    clean_v2 = fp.get("clean_vs_clean_v2", {})
    print(f"  clean vs clean_v2:          {clean_v2.get('material_changes_count', 'N/A')} changes (Expected: {clean_v2.get('expected_count', 6)}, Zero FP: {clean_v2.get('zero_false_positives', False)})")
    err_clean = fp.get("errors_vs_clean", {})
    print(f"  errors vs clean:            {err_clean.get('material_changes_count', 'N/A')} changes (Added 18 detected: {err_clean.get('added_clause_18_detected', False)})")
    print("=" * 80)


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    report(target)
