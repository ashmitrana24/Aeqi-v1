"""Clause truth script for clean_consulting_agreement.pdf and amount_and_date_discrepancy.pdf."""

from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from clauseguard.parsing.parse_document import parse_document

DOCS = [
    "clean_consulting_agreement.pdf",
    "amount_and_date_discrepancy.pdf",
]

def main():
    for fname in DOCS:
        pdf_path = Path(__file__).resolve().parent.parent.parent / "frontend" / "public" / "samples" / fname
        if not pdf_path.exists():
            print(f"Error: {pdf_path} not found")
            continue

        parsed = parse_document(pdf_path.read_bytes())
        print("=" * 80)
        print(f"DOCUMENT: {fname} (Total clauses: {len(parsed.clauses)})")
        print("=" * 80)

        for idx, c in enumerate(parsed.clauses):
            preview = c.text[:150].replace("\n", " ")
            print(f"Clause id: {c.clause_id} | order_index: {idx} | heading: {c.heading} | text[:150]: {preview}")

        print("\n--- CLAUSE 4 FULL TEXT ---")
        c4 = next((c for c in parsed.clauses if c.clause_id == "4"), None)
        if c4:
            print(f"id: {c4.clause_id} | heading: {c4.heading}")
            print(f"Full text:\n{c4.text}")
        else:
            print("Clause 4 not found.")

        # Check for any clause with 'compensation' or 'payment' in heading
        pay_clauses = [c for c in parsed.clauses if any(k in (c.heading or "").lower() for k in ("compensation", "payment"))]
        if pay_clauses:
            print("\nClauses with 'Compensation' or 'Payment' in heading:")
            for pc in pay_clauses:
                print(f"id: {pc.clause_id} | heading: {pc.heading}")
                print(f"Full text:\n{pc.text}")
        else:
            print("\nNo clause heading contains 'Compensation' or 'Payment'.")

        print("\n--- STATEMENT OF WORK SEARCH ---")
        sow_matches = []
        for idx, c in enumerate(parsed.clauses):
            if "statement of work" in c.text.lower() or "statement of work" in (c.heading or "").lower():
                sow_matches.append((c.clause_id, c.heading, c.text))

        if sow_matches:
            for cid, hd, txt in sow_matches:
                print(f"Match in Clause id {cid} ({hd}):\n{txt}")
        else:
            print("Zero matches found for 'Statement of Work' in all clause text.")
        print()

if __name__ == "__main__":
    main()
