"""Print top 6 clauses for payment questions on both contracts."""

from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from clauseguard.db.session import get_session_factory
from clauseguard.db.models import Document
from clauseguard.ask.retrieval import retrieve_evidence

QUERIES = [
    "What are the payment terms?",
    "How much is paid?",
    "What is the fee amount?",
]

DOCS = [
    "clean_consulting_agreement.pdf",
    "amount_and_date_discrepancy.pdf",
]

def main():
    session = get_session_factory()()
    for fname in DOCS:
        doc = session.query(Document).filter(Document.original_filename == fname).first()
        if not doc:
            print(f"Error: {fname} not found in DB")
            continue
        print("=" * 80)
        print(f"DOCUMENT: {fname} (ID: {doc.id})")
        print("=" * 80)
        for q in QUERIES:
            print(f"\nQuery: {q}")
            res = retrieve_evidence(doc.id, q, session=session, top_k=6)
            for rank, (c, score) in enumerate(zip(res.chunks, res.scores), 1):
                heading_match = any(w in (c.heading or "").lower() for w in ("payment", "compensation", "fee", "remuneration"))
                flag = " [HEADING MATCH]" if heading_match else ""
                print(f"  Rank {rank}: id={c.clause_id:<12} | heading={repr(c.heading):<35} | score={score:8.4f}{flag}")
        print()

if __name__ == "__main__":
    main()
