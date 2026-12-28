"""Findings and integrity score for the sample PDFs offered on the website.

The Samples page shows these results, and frontend/tests/site-pages.test.tsx compares the
page with the saved file. Run it again after changing a detector, the score or a sample.

Usage (from the repo root, clean tree):
    python eval/sample_findings.py --output eval/results/sample_findings.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from integrity_calibration import _git

_ROOT = Path(__file__).resolve().parent.parent
_SAMPLES = _ROOT / "frontend" / "public" / "samples"
_FILES = (
    "clean_consulting_agreement.pdf",
    "amount_and_date_discrepancy.pdf",
    "post_creation_edited_contract.pdf",
)


def analyse(path: Path) -> dict[str, Any]:
    from clauseguard.config import get_settings
    from clauseguard.consistency import ConsistencySettings
    from clauseguard.consistency import analyze as check_consistency
    from clauseguard.forensics.models import ForensicsSettings
    from clauseguard.forensics.run import analyze as check_file
    from clauseguard.parsing.parse_document import parse_document
    from clauseguard.risk.aggregate import summarize
    from clauseguard.risk.catalog import get_finding_type_info

    data = path.read_bytes()
    parsed = parse_document(data)
    reports = {
        "forensics": check_file(data, ForensicsSettings()),
        "consistency": check_consistency(parsed, ConsistencySettings()),
    }
    findings = [f for report in reports.values() for f in report.findings]
    summary = summarize(
        findings,
        {
            "needs_ocr": parsed.needs_ocr,
            "clause_count": len(parsed.clauses),
            "unsegmented": len(parsed.clauses) < 2 or any(c.kind == "unsegmented" for c in parsed.clauses),
            "analysis_runs": [
                {
                    "module": module,
                    "status": report.status,
                    "detector_status": {"detectors": [d.model_dump() for d in report.detectors]},
                }
                for module, report in reports.items()
            ],
        },
        get_settings(),
    )
    return {
        "file": path.name,
        "pages": len(parsed.pages),
        "clauses": len(parsed.clauses),
        "score": summary.score,
        "band": summary.band,
        "findings": [
            {
                "type": f.type,
                "title": get_finding_type_info(f.type).title,
                "severity": str(getattr(f.severity, "value", f.severity)).lower(),
                "explanation": f.explanation,
            }
            for f in findings
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if _git("status", "--porcelain"):
        print("Refusing to run on a dirty git working tree. Commit first.", file=sys.stderr)
        return 1

    payload = {
        "created_at": datetime.now(UTC).isoformat(),
        "git_commit": _git("rev-parse", "HEAD"),
        "samples": [analyse(_SAMPLES / name) for name in _FILES],
    }
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for sample in payload["samples"]:
        print(sample["file"], sample["score"], sample["band"], [(f["type"], f["severity"]) for f in sample["findings"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
