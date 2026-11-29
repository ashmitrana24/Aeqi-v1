"""Live check on errors fixture vs clean_v2 and vs clean comparison summary.

Saves output to eval/results/compare_summary_live_<timestamp>.json.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_BACKEND_SRC = _ROOT / "backend" / "src"
if str(_BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(_BACKEND_SRC))

from clauseguard.compare.engine import compare_documents
from clauseguard.compare.summary import batch_material_changes, explain_changes
from clauseguard.config import get_settings
from clauseguard.parsing.parse_document import parse_document

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def main():
    cfg = get_settings()
    fixtures_dir = _ROOT / "backend" / "tests" / "fixtures" / "compare"
    errors_pdf = fixtures_dir / "software_services_agreement_india_errors.pdf"
    clean_v2_pdf = fixtures_dir / "software_services_agreement_india_clean_v2.pdf"
    clean_pdf = fixtures_dir / "software_services_agreement_india_clean.pdf"

    print("Parsing documents...")
    doc_errors = parse_document(errors_pdf.read_bytes())
    doc_clean_v2 = parse_document(clean_v2_pdf.read_bytes())
    doc_clean = parse_document(clean_pdf.read_bytes())

    runs = [
        ("errors_vs_clean_v2", doc_errors, doc_clean_v2),
        ("errors_vs_clean", doc_errors, doc_clean),
    ]

    results = {
        "timestamp": datetime.now(UTC).isoformat(),
        "provider": cfg.llm_provider,
        "comparisons": {},
    }

    for label, doc_a, doc_b in runs:
        print(f"\n--- Running comparison: {label} ---")
        comp = compare_documents(doc_a.clauses, doc_b.clauses)
        material_changes = comp["material_changes"]
        batches = batch_material_changes(material_changes, max_batch_size=10)
        print(f"Material changes: {len(material_changes)}, Batches: {len(batches)}")

        summary_resp = explain_changes(material_changes, cfg, consent_granted=True)
        summary_text = summary_resp.get("summary", "")
        verified = summary_resp.get("verified", False)
        error_reason = summary_resp.get("error_reason")
        verification_note = summary_resp.get("verification_note")

        kept_sentences = [s for s in summary_text.split("\n") if s.strip()] if summary_text else []
        kept_count = len(kept_sentences)

        print(f"Verified: {verified}")
        print(f"Error reason: {error_reason}")
        print(f"Verification note: {verification_note}")
        print(f"Sentences kept: {kept_count}")
        print(f"Summary preview:\n{summary_text[:300]}")

        results["comparisons"][label] = {
            "material_changes_count": len(material_changes),
            "batches_count": len(batches),
            "verified": verified,
            "error_reason": error_reason,
            "verification_note": verification_note,
            "sentences_kept": kept_count,
            "summary": summary_text,
            "citations_count": len(summary_resp.get("citations", [])),
        }

    out_dir = _ROOT / "eval" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    out_file = out_dir / f"compare_summary_live_{ts}.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"\nSaved results to: {out_file.relative_to(_ROOT)}")


if __name__ == "__main__":
    main()
