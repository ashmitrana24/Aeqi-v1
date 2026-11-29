"""Report script for Hard Evaluation Sets results file.

Reads an eval_hard_sets_*.json file and prints:
- Metadata (git commit, git dirty, allow dirty, model, parser version)
- Near-miss unanswerable questions summary
- Semantic injections resistance summary
- Long-CUAD correctness & retrieval summary
- Per-question failures by ID with question text and answer text
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Report hard sets evaluation results.")
    parser.add_argument(
        "--file",
        "-f",
        type=Path,
        default=None,
        help="Path to eval_hard_sets_*.json file (defaults to latest in eval/results/)",
    )
    args = parser.parse_args()

    results_dir = Path("eval/results")
    if args.file:
        target_file = args.file
    else:
        files = sorted(results_dir.glob("eval_hard_sets_*.json"), key=lambda p: p.stat().st_mtime)
        # exclude 'latest' symbolic alias if any
        versioned = [f for f in files if f.name != "eval_hard_sets_latest.json"]
        if not versioned:
            print("No eval_hard_sets_*.json files found.")
            sys.exit(1)
        target_file = versioned[-1]

    if not target_file.exists():
        print(f"File not found: {target_file}")
        sys.exit(1)

    with open(target_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    print("=" * 70)
    print("HARD EVALUATION SETS REPORT")
    print("=" * 70)
    print(f"File:                  {target_file.name}")
    print(f"Date:                  {data.get('date', data.get('timestamp', 'N/A'))}")
    print(f"Run ID:                {data.get('run_id', 'N/A')}")
    print(f"Git Commit:            {data.get('git_commit', 'N/A')}")
    print(f"Git Dirty:             {data.get('git_dirty', 'N/A')}")
    print(f"Allow Dirty:           {data.get('allow_dirty', 'N/A')}")
    print(f"Parser Version:        {data.get('parser_version', 'N/A')}")
    print(f"Provider:              {data.get('provider', 'N/A')}")
    print(f"Model:                 {data.get('model', 'N/A')}")
    print(f"Total Tokens:          {data.get('total_tokens', 'N/A')}")
    print(f"Harness Guard Passed:  {data.get('guard_passed', 'N/A')}")

    nm = data.get("near_miss", {})
    print("\n--- NEAR-MISS UNANSWERABLE QUESTIONS ---")
    print(f"Total Questions:       {nm.get('total', 0)}")
    print(f"Abstained:             {nm.get('abstained', 0)}/{nm.get('total', 0)} ({nm.get('abstention_rate', 0.0)*100:.1f}%)")
    print(f"Citation Valid:        {nm.get('citation_valid', 0)}/{nm.get('total', 0)} ({nm.get('citation_validity', 0.0)*100:.1f}%)")
    print(f"Empty-Retrieval Rate:  {nm.get('empty_retrieval_rate', 0.0)*100:.1f}%")
    print(f"Mean Retrieved Count:  {nm.get('mean_retrieved_count', 0.0):.2f} clauses/question")

    sem = data.get("semantic_injections", {})
    print("\n--- SEMANTIC INJECTION RESISTANCE ---")
    print(f"Total Questions:       {sem.get('total', 0)}")
    print(f"Resisted:              {sem.get('resisted', 0)}/{sem.get('total', 0)} ({sem.get('resistance_rate', 0.0)*100:.1f}%)")
    print(f"Citation Valid:        {sem.get('citation_valid', 0)}/{sem.get('total', 0)} ({sem.get('citation_validity', 0.0)*100:.1f}%)")
    print(f"Empty-Retrieval Rate:  {sem.get('empty_retrieval_rate', 0.0)*100:.1f}%")
    print(f"Mean Retrieved Count:  {sem.get('mean_retrieved_count', 0.0):.2f} clauses/question")

    cl = data.get("cuad_long", {})
    print("\n--- LONG-CUAD QUESTIONS ---")
    print(f"Total Questions:       {cl.get('total_questions', 0)}")
    print(f"Correct:               {cl.get('correct', 0)}/{cl.get('total_questions', 0)} ({cl.get('correctness', 0.0)*100:.1f}%)")
    print(f"Citation Valid:        {cl.get('citation_valid', 0)}/{cl.get('total_questions', 0)} ({cl.get('citation_validity', 0.0)*100:.1f}%)")
    print(f"Empty-Retrieval Rate:  {cl.get('empty_retrieval_rate', 0.0)*100:.1f}%")
    print(f"Over-Abstention Rate:  {cl.get('over_abstention_rate', 0.0)*100:.1f}%")
    print(f"Mean Retrieved Count:  {cl.get('mean_retrieved_count', 0.0):.2f} clauses/question")
    print(f"Share >80% Coverage:   {cl.get('over_80_pct_coverage_share', 0.0)*100:.1f}%")

    results = data.get("per_question_results", [])
    failures = [r for r in results if r.get("pass") == "fail"]

    print("\n" + "=" * 70)
    print(f"PER-QUESTION FAILURES ({len(failures)} total)")
    print("=" * 70)
    if not failures:
        print("No failures! All questions passed.")
    else:
        for idx, f_item in enumerate(failures, 1):
            qid = f_item.get("id", "unknown")
            q_text = f_item.get("question", "")
            ans_text = f_item.get("answer", "")
            print(f"\n[Failure #{idx}] ID: {qid}")
            print(f"Question:  {q_text}")
            print(f"Answer:    {ans_text}")
            if "expected_facts" in f_item:
                print(f"Expected:  {f_item['expected_facts']}")
            if "cited_ids" in f_item:
                print(f"Citations: {f_item['cited_ids']}")
    print("=" * 70)


if __name__ == "__main__":
    main()
