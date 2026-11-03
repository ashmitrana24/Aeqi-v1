"""List failed questions from an evaluation results JSON file.

Prints question id, type, answer, cited ids, retrieved ids, and verification warnings
for every record with citation_valid == False or correct == False.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CLAUSE_CITE_RE = re.compile(
    r"\[(?:Clause|Section|Sec\.?|c)?\s*([a-zA-Z0-9_.-]+(?:\s+[a-zA-Z0-9_.-]+)*)\]",
    re.IGNORECASE,
)


def list_failures(filepath: str | Path) -> list[dict]:
    p = Path(filepath)
    if not p.exists():
        print(f"Error: File not found: {p}", file=sys.stderr)
        sys.exit(1)

    data = json.loads(p.read_text(encoding="utf-8"))
    records = (
        data.get("per_question_results")
        or data.get("results")
        or data.get("records")
        or (data if isinstance(data, list) else [])
    )

    failures: list[dict] = []
    for r in records:
        cit_valid = r.get("citation_valid", True)
        correct = r.get("correct", True)
        if (cit_valid is False) or (correct is False):
            failures.append(r)

    print(f"File: {p}")
    print(f"Total records: {len(records)}, Failures: {len(failures)}")
    print("=" * 80)

    for i, r in enumerate(failures, 1):
        qid = r.get("question_id", "N/A")
        qtype = r.get("type", "N/A")
        ans = r.get("answer", "")
        cit_valid_val = r.get("citation_valid", True)
        correct_val = r.get("correct", True)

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

        print(f"[{i}] Question ID:          {qid}")
        print(f"    Type:                 {qtype}")
        print(f"    Citation Valid:       {cit_valid_val}")
        print(f"    Correct:              {correct_val}")
        print(f"    Cited IDs:            {cited_ids}")
        print(f"    Retrieved IDs:        {retrieved_ids}")
        print(f"    Verification Warnings: {warnings}")
        print(f"    Answer:               {ans}")
        print("-" * 80)

    return failures


def main() -> None:
    if sys.stdout.encoding.lower() != "utf-8":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if len(sys.argv) < 2:
        print("Usage: python list_failures.py <path_to_eval_results.json>")
        sys.exit(1)

    list_failures(sys.argv[1])


if __name__ == "__main__":
    main()
