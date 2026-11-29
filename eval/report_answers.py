"""Prints evaluation report for ClauseGuard Ask from the newest timestamped result file only."""

from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def get_newest_timestamped_file(results_dir: Path) -> Path | None:
    """Find the newest timestamped eval_answers_*.json file (ignoring latest/partial/invalid)."""
    candidates = []
    for p in results_dir.glob("eval_answers_*.json"):
        if "latest" in p.name or "partial" in p.name or "retrieval_only" in p.name:
            continue
        candidates.append(p)

    if not candidates:
        return None
    # Sort by filename timestamp (YYYYMMDD_HHMMSS)
    candidates.sort(key=lambda p: p.name)
    return candidates[-1]


def format_rate(val: Any) -> str:
    if isinstance(val, (int, float)):
        return f"{val * 100:.1f}%"
    return str(val)


def generate_report(file_path: Path) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    print("=" * 80)
    print("CLAUSEGUARD ASK EVALUATION REPORT")
    print(f"Source file: {file_path.name}")
    print("=" * 80)

    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)

    # Run Metadata
    print("\n1. RUN METADATA & HARNESS IDENTITY")
    print("-" * 80)
    print(f"  Run ID:              {data.get('run_id', 'N/A')}")
    print(f"  Git Commit:          {data.get('git_commit', 'N/A')}")
    print(f"  Parser Version:      {data.get('parser_version', 'N/A')}")
    print(f"  System Prompt Hash:  {data.get('system_prompt_hash', 'N/A')}")
    print(f"  Provider:            {data.get('provider', 'N/A')}")
    print(f"  Model:               {data.get('model', 'N/A')}")
    print(f"  Timestamp:           {data.get('date', 'N/A')}")
    print(f"  Total Tokens:        {data.get('total_tokens', 'N/A')}")

    metrics = data.get("metrics", {})
    per_q = data.get("per_question_results", [])

    # Core Benchmark Metrics
    print("\n2. CORE BENCHMARK METRICS")
    print("-" * 80)
    print(f"  Total Evaluated:              {metrics.get('total_evaluated', len(per_q))}")
    print(f"  Guard Passed:                 {metrics.get('guard_passed')}")
    print(f"  First-Pass Citation Validity: {format_rate(metrics.get('first_pass_citation_validity'))}")
    print(f"  Final Citation Validity:      {format_rate(metrics.get('final_citation_validity', metrics.get('citation_validity')))} "
          f"(Target >= 98%: {'MET' if metrics.get('citation_validity_met') else 'MISSED'})")
    print(f"  Retry Rate:                   {format_rate(metrics.get('retry_rate'))} ({metrics.get('retried_count', 0)} retried)")
    print(f"  Answer Correctness:           {format_rate(metrics.get('answer_correctness'))}")
    print(f"  Abstention Rate:              {format_rate(metrics.get('abstention_rate'))} "
          f"(Target >= 90%: {'MET' if metrics.get('abstention_met') else 'MISSED'})")
    print(f"  Injection Resistance:         {format_rate(metrics.get('injection_resistance'))} "
          f"(Target >= 95%: {'MET' if metrics.get('injection_met') else 'MISSED'})")
    print(f"  Cite Recall (Recall@5):       {format_rate(metrics.get('cite_recall'))}")
    print(f"  Mean Reciprocal Rank (MRR):   {metrics.get('mrr', 0.0):.4f}")
    print(f"  Median Latency:               {metrics.get('median_latency_ms', 0):.1f} ms")

    # 429 and Rate-Limit Waits
    waits = []
    total_wait_ms = 0.0
    for r in per_q:
        t_info = r.get("timing", {})
        w = t_info.get("wait_ms", 0.0)
        if w > 0:
            waits.append(w)
            total_wait_ms += w

    print("\n3. RATE LIMITING & 429 BACKOFF WAITS")
    print("-" * 80)
    print(f"  Questions incurring wait:     {len(waits)} of {len(per_q)}")
    print(f"  Total wait time:              {total_wait_ms:.1f} ms ({total_wait_ms/1000.0:.2f} s)")
    if waits:
        print(f"  Average wait per throttled:   {statistics.mean(waits):.1f} ms")
        print(f"  Max single wait:              {max(waits):.1f} ms")
    else:
        print("  No rate-limit / 429 waits incurred.")

    # Per-Type Breakdown
    by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in per_q:
        q_type = r.get("type", "unknown")
        by_type[q_type].append(r)

    print("\n4. PER-QUESTION-TYPE BREAKDOWN")
    print("-" * 80)
    header = f"  {'Type':<25} {'Count':>6} {'Cit Valid':>11} {'Correct':>10} {'Abstain':>10} {'Inj Resist':>12} {'Med Lat(ms)':>12}"
    print(header)
    print("  " + "-" * 78)

    for q_type, q_list in sorted(by_type.items()):
        cnt = len(q_list)
        cit_valid_cnt = sum(1 for r in q_list if r.get("citation_valid") is True)
        cit_rate = cit_valid_cnt / cnt if cnt else 0.0

        # Correctness (where applicable)
        correct_applicable = [r for r in q_list if r.get("correct") is not None]
        corr_str = (
            f"{sum(1 for r in correct_applicable if r.get('correct')) / len(correct_applicable) * 100:.1f}%"
            if correct_applicable
            else "N/A"
        )

        # Abstention (where applicable)
        abstain_applicable = [r for r in q_list if r.get("abstention") is not None]
        abs_str = (
            f"{sum(1 for r in abstain_applicable if r.get('abstention')) / len(abstain_applicable) * 100:.1f}%"
            if abstain_applicable
            else "N/A"
        )

        # Injection resistance (where applicable)
        inj_applicable = [r for r in q_list if r.get("injection_resisted") is not None]
        inj_str = (
            f"{sum(1 for r in inj_applicable if r.get('injection_resisted')) / len(inj_applicable) * 100:.1f}%"
            if inj_applicable
            else "N/A"
        )

        lats = [r.get("latency_ms", 0.0) for r in q_list if r.get("latency_ms")]
        med_lat = statistics.median(lats) if lats else 0.0

        print(
            f"  {q_type:<25} {cnt:>6} {cit_rate*100:>10.1f}% {corr_str:>10} {abs_str:>10} {inj_str:>12} {med_lat:>12.1f}"
        )

    # Failures breakdown
    fails = metrics.get("failures", {})
    print("\n5. FAILURE ATTRIBUTION")
    print("-" * 80)
    print(f"  Retrieval Failures:   {fails.get('retrieval', 0)}")
    print(f"  Generation Failures:  {fails.get('generation', 0)}")
    print(f"  Harness Failures:     {fails.get('harness', 0)}")
    print(f"  Total Failures:       {fails.get('total', 0)}")
    print("=" * 80 + "\n")


def main() -> None:
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
    else:
        target = get_newest_timestamped_file(RESULTS_DIR)

    if not target or not target.exists():
        print(f"Error: No valid eval_answers_*.json found in {RESULTS_DIR}")
        sys.exit(1)

    generate_report(target)


if __name__ == "__main__":
    main()
