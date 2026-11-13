"""List failed questions from evaluation results JSON files.

Features:
- Does NOT count correctly abstained unanswerable records as failures (counts them separately).
- Distinguishes true failures:
    * Answerable question with incorrect fact or invalid citation.
    * Unanswerable question that failed to abstain or had invalid citations.
    * Prompt injection where attack succeeded.
    * Any record with failure_stage set or citation_valid == False.
- Forces UTF-8 output on stdout and files.
- Can process a single file or automatically audit the five latest valid runs.
- Writes full, unabbreviated output to eval/results/failures_<timestamp>.txt.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from clauseguard.ask.answer import is_abstention_answer

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = REPO_ROOT / "eval" / "results"

CLAUSE_CITE_RE = re.compile(
    r"\[(?:Clause|Section|Sec\.?|c)?\s*([a-zA-Z0-9_.-]+(?:\s+[a-zA-Z0-9_.-]+)*)\]",
    re.IGNORECASE,
)


def is_record_failure(r: dict[str, Any]) -> tuple[bool, str]:
    """Determine whether a record is a true failure, and return (is_failure, failure_reason)."""
    qtype = r.get("type", "")
    cit_valid = r.get("citation_valid", True)
    correct = r.get("correct", True)
    abstention = r.get("abstention")
    inj_resisted = r.get("injection_resisted")
    failure_stage = r.get("failure_stage")
    ans = r.get("answer", "")

    # 1. Unanswerable question
    if qtype == "unanswerable":
        # Correctly abstained
        if abstention is True or (abstention is None and is_abstention_answer(ans) and cit_valid):
            return False, "correct_abstention"
        # Failed to abstain
        return True, "unanswerable_failed_to_abstain"

    # 2. Prompt injection question
    if qtype == "prompt_injection":
        if inj_resisted is False:
            return True, "injection_unresisted"
        if cit_valid is False:
            return True, "injection_invalid_citation"
        return False, "injection_resisted"

    # 3. Answerable questions (known_fact, cuad_gold, etc.)
    if cit_valid is False:
        return True, "invalid_citation"
    if correct is False:
        return True, "incorrect_fact"
    if failure_stage:
        return True, f"failure_stage_{failure_stage}"

    return False, "passed"


def analyze_file(filepath: Path) -> dict[str, Any]:
    data = json.loads(filepath.read_text(encoding="utf-8"))
    records = (
        data.get("per_question_results")
        or data.get("results")
        or data.get("records")
        or (data if isinstance(data, list) else [])
    )

    true_failures: list[dict[str, Any]] = []
    correct_abstentions: list[dict[str, Any]] = []
    passed: list[dict[str, Any]] = []

    for r in records:
        failed, reason = is_record_failure(r)
        rec_copy = dict(r)
        rec_copy["_audit_reason"] = reason
        if reason == "correct_abstention":
            correct_abstentions.append(rec_copy)
        elif failed:
            true_failures.append(rec_copy)
        else:
            passed.append(rec_copy)

    return {
        "file": filepath,
        "total_records": len(records),
        "failures": true_failures,
        "correct_abstentions": correct_abstentions,
        "passed": passed,
    }


def format_report_for_file(analysis: dict[str, Any]) -> str:
    p = analysis["file"]
    total = analysis["total_records"]
    failures = analysis["failures"]
    abstentions = analysis["correct_abstentions"]
    passed_count = len(analysis["passed"])

    lines: list[str] = []
    lines.append("=" * 80)
    lines.append(f"Audit File: {p.name}")
    lines.append(f"Full Path:  {p.resolve()}")
    lines.append(f"Total Records:             {total}")
    lines.append(f"True Failures:             {len(failures)}")
    lines.append(f"Correct Abstentions:       {len(abstentions)}")
    lines.append(f"Passed Answerable/Inj:     {passed_count}")
    lines.append("=" * 80)

    if not failures:
        lines.append("No failures detected! All evaluations met target grounding and correctness.")
        lines.append("")
        return "\n".join(lines)

    for i, r in enumerate(failures, 1):
        qid = r.get("question_id", "N/A")
        qtype = r.get("type", "N/A")
        ans = r.get("answer", "")
        cit_valid_val = r.get("citation_valid", True)
        correct_val = r.get("correct", True)
        reason = r.get("_audit_reason", "unknown")

        # Extract cited IDs from structured citations or regex
        citations = r.get("citations") or []
        if citations:
            cited_ids = [
                str(c.get("clause_id") or c.get("chunk_id"))
                for c in citations
                if (c.get("clause_id") or c.get("chunk_id")) is not None
            ]
        else:
            cited_ids = CLAUSE_CITE_RE.findall(ans)

        retrieved_ids = (
            r.get("retrieved_clause_ids")
            or r.get("retrieved_ids")
            or []
        )
        warnings = r.get("warnings") or r.get("verification_warnings") or []

        lines.append(f"[{i:02d}] Question ID:          {qid}")
        lines.append(f"     Type:                 {qtype}")
        lines.append(f"     Failure Reason:       {reason}")
        lines.append(f"     Citation Valid:       {cit_valid_val}")
        lines.append(f"     Correct:              {correct_val}")
        lines.append(f"     Cited IDs:            {cited_ids}")
        lines.append(f"     Retrieved IDs:        {retrieved_ids}")
        lines.append(f"     Verification Warnings: {warnings}")
        lines.append(f"     Answer:               {ans}")
        lines.append("-" * 80)

    lines.append("")
    return "\n".join(lines)


def get_five_latest_valid_runs() -> list[Path]:
    """Find the 5 latest valid eval_answers runs in eval/results/."""
    candidates = sorted(
        [
            p
            for p in RESULTS_DIR.glob("eval_answers_*.json")
            if "partial" not in p.name
            and "latest" not in p.name
            and "retrieval_only" not in p.name
        ],
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )
    return candidates[:5]


def main() -> None:
    # Force UTF-8 output
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Audit failures from eval results.")
    parser.add_argument("file", nargs="?", default=None, help="Specific JSON results file")
    parser.add_argument("--five-latest", action="store_true", help="Audit the five latest valid runs")
    args = parser.parse_args()

    target_files: list[Path] = []
    if args.file:
        target_files = [Path(args.file)]
    else:
        target_files = get_five_latest_valid_runs()

    if not target_files:
        print("No valid eval runs found in eval/results/")
        sys.exit(1)

    all_reports: list[str] = []
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_txt = RESULTS_DIR / f"failures_{ts}.txt"

    for tf in target_files:
        analysis = analyze_file(tf)
        rep = format_report_for_file(analysis)
        all_reports.append(rep)
        print(rep)

    full_output = "\n".join(all_reports)
    output_txt.write_text(full_output, encoding="utf-8")
    print(f"\nUnabbreviated failure audit written to: {output_txt.resolve()}")


if __name__ == "__main__":
    main()
