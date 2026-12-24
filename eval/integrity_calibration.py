"""Measure detector reliability and check the integrity-band threshold.

Each document is analysed once. From the same per-document records the script reports:
- per finding type: how often it raises a scored finding on clean contracts (false alarms);
- per tamper type: how often the expected finding type fires (recall);
- how the medium-band threshold trades false alarms against recall.

The threshold is chosen on train_val only, by the rule in choose_threshold(), which was
fixed before the first run. The test split is only read with --report-test.

Usage (from the repo root, clean tree):
    python eval/integrity_calibration.py --data-dir data/generated_seed4242
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent
_BACKEND_SRC = _ROOT / "backend" / "src"
if str(_BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(_BACKEND_SRC))

EXPECTED_TYPES: dict[str, set[str]] = {
    "amount_figure_only": {"figure_words_mismatch"},
    "date_shift": {"date_order_conflict", "effective_date_conflict", "term_length_conflict"},
    "party_swap": {"party_name_variant"},
    "xref_break": {"dangling_reference"},
    "clause_delete": {"dangling_reference", "numbering_gap"},
    "incremental_edit": {"incremental_update"},
    "hidden_text": {"hidden_text"},
}
# clause_delete and party_swap are left out: their weak recall is a detector limit,
# so no band threshold can repair it.
THRESHOLD_TAMPERS = ("amount_figure_only", "date_shift", "xref_break", "incremental_edit", "hidden_text")
CANDIDATE_THRESHOLDS = (1, 8, 10, 16, 20, 28, 40)
MAX_CLEAN_CUAD_FLAGGED = 0.15
MIN_TAMPER_RECALL = 0.90


def rate(hits: int, total: int) -> dict[str, Any]:
    """Count, rate and Wilson 95% interval. A rate with no documents is None, never 0."""
    if total == 0:
        return {"hits": 0, "total": 0, "rate": None, "ci95": None}
    z = 1.959964
    p = hits / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return {
        "hits": hits,
        "total": total,
        "rate": round(p, 4),
        "ci95": [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)],
    }


def is_scored(finding: dict[str, Any]) -> bool:
    """Mirror of the aggregator: low and uncertain findings are notes, not alarms."""
    return finding["severity"] in ("critical", "high", "medium") and not finding["details"].get("uncertain")


def analyse_one(task: tuple[str, dict[str, Any]]) -> dict[str, Any]:
    pdf_path, label = task
    from clauseguard.consistency import ConsistencySettings
    from clauseguard.consistency import analyze as analyze_consistency
    from clauseguard.forensics.models import ForensicsSettings
    from clauseguard.forensics.run import analyze as analyze_forensics
    from clauseguard.parsing.parse_document import parse_document

    record = {
        "doc_id": label["doc_id"],
        "source_type": label["source_type"],
        "tamper_types": label["tamper_types"],
        "findings": [],
        "error": None,
    }
    try:
        data = Path(pdf_path).read_bytes()
        reports = [
            analyze_forensics(data, ForensicsSettings(budget_seconds=60.0)),
            analyze_consistency(parse_document(data), ConsistencySettings(budget_seconds=60.0)),
        ]
        for report in reports:
            for f in report.findings:
                record["findings"].append(
                    {
                        "type": f.type,
                        "module": f.module,
                        "severity": str(getattr(f.severity, "value", f.severity)).lower(),
                        "details": {"uncertain": bool((f.details or {}).get("uncertain"))},
                    }
                )
    except Exception as exc:  # reported in the output and makes the run fail
        record["error"] = f"{type(exc).__name__}: {exc}"
    return record


def detector_reliability(records: list[dict[str, Any]]) -> dict[str, Any]:
    from clauseguard.risk.catalog import CATALOG

    clean = {
        src: [r for r in records if not r["tamper_types"] and r["source_type"] == src]
        for src in ("synthetic", "cuad")
    }
    false_alarms = {
        ftype: {
            f"clean_{src}": rate(
                sum(any(f["type"] == ftype and is_scored(f) for f in r["findings"]) for r in docs), len(docs)
            )
            for src, docs in clean.items()
        }
        for ftype in CATALOG
    }
    # Notes never move the score, but a note that is rare on clean files is unused signal.
    notes = {
        ftype: {
            f"clean_{src}": rate(sum(any(f["type"] == ftype for f in r["findings"]) for r in docs), len(docs))
            for src, docs in clean.items()
        }
        for ftype in CATALOG
    }
    recall = {}
    for tamper, expected in EXPECTED_TYPES.items():
        docs = [r for r in records if tamper in r["tamper_types"]]
        recall[tamper] = {
            "expected_types": sorted(expected),
            "any_note": rate(sum(any(f["type"] in expected for f in r["findings"]) for r in docs), len(docs)),
            "scored": rate(
                sum(any(f["type"] in expected and is_scored(f) for f in r["findings"]) for r in docs), len(docs)
            ),
        }
    return {"false_alarms_by_type": false_alarms, "any_note_by_type": notes, "recall_by_tamper": recall}


def band_rates(records: list[dict[str, Any]], medium_threshold: int) -> dict[str, Any]:
    """Share of documents placed in the medium or high band at a given threshold."""
    from clauseguard.config import get_settings
    from clauseguard.risk.aggregate import summarize

    settings = get_settings().model_copy(update={"risk_medium_threshold": medium_threshold})
    flagged = {r["doc_id"]: summarize(r["findings"], {}, settings).band != "low" for r in records}

    def group(docs: list[dict[str, Any]]) -> dict[str, Any]:
        return rate(sum(flagged[r["doc_id"]] for r in docs), len(docs))

    out = {
        "clean_synthetic": group([r for r in records if not r["tamper_types"] and r["source_type"] == "synthetic"]),
        "clean_cuad": group([r for r in records if not r["tamper_types"] and r["source_type"] == "cuad"]),
    }
    for tamper in EXPECTED_TYPES:
        out[tamper] = group([r for r in records if tamper in r["tamper_types"]])
    return out


def choose_threshold(sweep: dict[int, dict[str, Any]]) -> int | None:
    """Lowest false-alarm rate on clean CUAD among thresholds that keep every
    THRESHOLD_TAMPERS recall at 90% or more and clean CUAD at 15% or less.
    Ties go to the lower (more cautious) threshold. None when nothing qualifies."""
    ok = [
        (rates["clean_cuad"]["rate"], threshold)
        for threshold, rates in sweep.items()
        if rates["clean_cuad"]["rate"] is not None
        and rates["clean_cuad"]["rate"] <= MAX_CLEAN_CUAD_FLAGGED
        and all((rates[t]["rate"] or 0.0) >= MIN_TAMPER_RECALL for t in THRESHOLD_TAMPERS)
    ]
    return min(ok)[1] if ok else None


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=_ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=_ROOT / "data" / "generated_seed4242")
    parser.add_argument("--report-test", action="store_true", help="Also report the test split at the shipped threshold")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if _git("status", "--porcelain"):
        print("Refusing to run on a dirty git working tree. Commit first.", file=sys.stderr)
        return 1

    labels = [json.loads(line) for line in (args.data_dir / "labels.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    wanted = {"train", "val", "train_val"} | ({"test"} if args.report_test else set())
    labels = [label for label in labels if label["split"] in wanted]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(analyse_one, [(str(args.data_dir / f"{x['doc_id']}.pdf"), x) for x in labels], chunksize=4))

    errors = [{"doc_id": r["doc_id"], "error": r["error"]} for r in results if r["error"]]
    ok_ids = {r["doc_id"] for r in results if not r["error"]}
    split_of = {label["doc_id"]: label["split"] for label in labels}
    dev = [r for r in results if r["doc_id"] in ok_ids and split_of[r["doc_id"]] != "test"]

    from clauseguard.config import get_settings

    shipped = get_settings().risk_medium_threshold
    sweep = {t: band_rates(dev, t) for t in CANDIDATE_THRESHOLDS}
    payload: dict[str, Any] = {
        "created_at": datetime.now(UTC).isoformat(),
        "git_commit": _git("rev-parse", "HEAD"),
        "dataset": args.data_dir.name,
        "documents": len(ok_ids),
        "errors": errors,
        "train_val": detector_reliability(dev),
        "threshold_sweep_train_val": sweep,
        "chosen_threshold": choose_threshold(sweep),
        "shipped_threshold": shipped,
    }
    if args.report_test:
        test = [r for r in results if r["doc_id"] in ok_ids and split_of[r["doc_id"]] == "test"]
        payload["test"] = {**detector_reliability(test), "bands_at_shipped_threshold": band_rates(test, shipped)}
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"{len(ok_ids)} documents, {len(errors)} errors; chosen {payload['chosen_threshold']}, shipped {shipped}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
