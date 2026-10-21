from clauseguard.db.session import get_session
from clauseguard.db.models import Document, Clause
from sqlalchemy import select
from clauseguard.ask.retrieval import retrieve_evidence, tokenize, INTENT_SYNONYMS
from clauseguard.ask.answer import execute_ask
from clauseguard.config import get_settings

def inspect():
    with get_session() as session:
        docs = session.execute(
            select(Document).where(Document.original_filename.ilike('%clean_consulting%'))
        ).scalars().all()
        print(f"Found {len(docs)} matching documents")
        if not docs:
            all_docs = session.execute(select(Document)).scalars().all()
            print(f"All docs ({len(all_docs)}):")
            for ad in all_docs:
                print(f"  {ad.id}: {ad.original_filename}")
            return

        doc = docs[0]
        doc_id = doc.id
        print(f"Inspecting doc {doc_id} ({doc.original_filename}):")
        
        clauses = session.execute(
            select(Clause).where(Clause.document_id == doc_id).order_by(Clause.order_idx)
        ).scalars().all()
        print(f"Total clauses: {len(clauses)}\n")

        print("=== ALL CLAUSES MENTIONING PAYMENT / FEES / COMPENSATION / INVOICE / REMUNERATION / CONSIDERATION / AMOUNTS ===")
        keywords = ["fee", "payment", "compensation", "remuneration", "invoice", "consideration", "amount", "price", "pay", "$", "rs", "inr"]
        matching_clauses = []
        for c in clauses:
            txt_lower = (c.text or "").lower()
            h_lower = (c.heading or "").lower()
            matched = [k for k in keywords if k in txt_lower or k in h_lower]
            if matched:
                matching_clauses.append((c, matched))
                print(f"Clause ID: {c.clause_id} | Heading: '{c.heading}' | Page: {c.page_start} | Matched: {matched}")
                print(f"Text:\n{c.text}\n{'-'*60}")
        
        print(f"Total matching clauses found: {len(matching_clauses)}\n")

        # Now test retrieval for "What are the payment terms?"
        query = "What are the payment terms?"
        print(f"\n=== RETRIEVAL RESULTS FOR QUERY: '{query}' ===")
        cfg = get_settings()
        retrieval_res = retrieve_evidence(doc_id, query, session=session)
        print(f"Has sufficient evidence: {retrieval_res.has_sufficient_evidence}")
        print(f"Is overview: {retrieval_res.is_overview}")
        print(f"Returned chunks ({len(retrieval_res.chunks)}):")
        for i, (chunk, score) in enumerate(zip(retrieval_res.chunks, retrieval_res.scores)):
            print(f"Rank {i+1}: Clause ID={chunk.clause_id}, Heading='{chunk.heading}', Page={chunk.page}, Score={score:.4f}")
            print(f"Text Snippet: {chunk.text[:200]}...\n")

        # Now run execute_ask to see exact prompt and result
        print("\n=== EXECUTE_ASK CALL ===")
        ask_res = execute_ask(doc_id, query, session=session, cfg=cfg)
        print(f"Answer: {ask_res.answer}")
        print(f"Status: {ask_res.status}")
        print(f"Verification: {ask_res.verification.is_grounded} (kind={ask_res.verification.kind})")
        print(f"Warnings: {ask_res.verification.warnings}")

if __name__ == "__main__":
    inspect()
