"""Integrity band of every CUAD v1 contract, measured on the current code.

All 510 contracts are analysed, with no sampling. CUAD is plain text, so only the
consistency checks run: the PDF forensic checks need a PDF and are not measured here.
These contracts were not altered by us, but many contain genuine drafting errors, so a
flagged contract is not always a false alarm. Parts of CUAD were used while developing
the rules, so this is not an unseen set.

Usage (from the repo root, clean tree):
    python eval/cuad_band_eval.py --output eval/results/cuad_band.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cuad_unseen_scan import parse_raw_text
from integrity_calibration import _git, is_scored, rate

_ROOT = Path(__file__).resolve().parent.parent
_CUAD_JSON = _ROOT / "data" / "raw" / "cuad" / "CUAD_v1.json"


def analyse_one(entry: tuple[str, str]) -> dict[str, Any]:
    title, text = entry
    from clauseguard.config import get_settings
    from clauseguard.consistency import ConsistencySettings, analyze
    from clauseguard.risk.aggregate import summarize

    row: dict[str, Any] = {"title": title, "band": None, "score": None, "scored_types": [], "error": None}
    try:
        parsed = parse_raw_text(text)
        if parsed is None:
            raise ValueError("empty contract text")
        report = analyze(parsed, ConsistencySettings(budget_seconds=60.0))
        coverage = {
            "needs_ocr": parsed.needs_ocr,
            "clause_count": len(parsed.clauses),
            "unsegmented": len(parsed.clauses) < 2 or any(c.kind == "unsegmented" for c in parsed.clauses),
            "analysis_runs": [
                {
                    "module": "consistency",
                    "status": report.status,
                    "detector_status": {"detectors": [d.model_dump() for d in report.detectors]},
                }
            ],
        }
        summary = summarize(list(report.findings), coverage, get_settings())
        row["band"], row["score"] = summary.band, summary.score
        row["scored_types"] = sorted(
            f.type
            for f in report.findings
            if is_scored(
                {
                    "severity": str(getattr(f.severity, "value", f.severity)).lower(),
                    "details": {"uncertain": bool((f.details or {}).get("uncertain"))},
                }
            )
        )
    except Exception as exc:  # reported in the output and makes the run fail
        row["error"] = f"{type(exc).__name__}: {exc}"
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    if _git("status", "--porcelain"):
        print("Refusing to run on a dirty git working tree. Commit first.", file=sys.stderr)
        return 1

    data = json.loads(_CUAD_JSON.read_text(encoding="utf-8"))["data"]
    entries = [(e["title"], e["paragraphs"][0]["context"]) for e in data]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(analyse_one, entries, chunksize=4))

    errors = [{"title": r["title"], "error": r["error"]} for r in rows if r["error"]]
    ok = [r for r in rows if not r["error"]]
    flagged = [r for r in ok if r["band"] != "low"]
    payload = {
        "created_at": datetime.now(UTC).isoformat(),
        "git_commit": _git("rev-parse", "HEAD"),
        "dataset": "CUAD v1, all contracts, plain text",
        "checks": "consistency only (no PDF forensics)",
        "documents": len(ok),
        "errors": errors,
        "bands": {band: rate(sum(r["band"] == band for r in ok), len(ok)) for band in ("low", "medium", "high")},
        "flagged": rate(len(flagged), len(ok)),
        "flagged_contracts_by_finding_type": dict(Counter(t for r in flagged for t in set(r["scored_types"])).most_common()),
        "flagged_contracts": [{k: r[k] for k in ("title", "band", "score", "scored_types")} for r in flagged],
    }
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"{len(ok)} contracts, {len(errors)} errors, {len(flagged)} flagged")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
