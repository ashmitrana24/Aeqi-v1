from clauseguard.db.session import get_session
from clauseguard.db.models import Document, Clause
from sqlalchemy import select
from clauseguard.ask.retrieval import retrieve_evidence, tokenize, INTENT_SYNONYMS
from clauseguard.ask.answer import execute_ask, construct_prompt
from clauseguard.config import get_settings

def run():
    with get_session() as session:
        doc = session.execute(
            select(Document).where(Document.original_filename.ilike('%clean_consulting%'))
        ).scalars().first()
        doc_id = doc.id
        query = "What are the payment terms?"
        cfg = get_settings()
        retrieval = retrieve_evidence(doc_id, query, session=session)
        print("=== RETRIEVAL CHUNKS & SCORES ===")
        for i, (chunk, score) in enumerate(zip(retrieval.chunks, retrieval.scores)):
            print(f"Rank {i+1}: Clause {chunk.clause_id} ({chunk.heading}), Score: {score:.4f}")
            print(f"Text snippet: {chunk.text[:250]}\n")

        print("=== HAS SUFFICIENT EVIDENCE ===")
        print(retrieval.has_sufficient_evidence)

        prompt, hidden = construct_prompt(query, retrieval)
        print("=== EXACT PROMPT CONTEXT SEEN BY MODEL ===")
        print(prompt)

if __name__ == "__main__":
    run()
