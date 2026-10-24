import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from clauseguard.db.session import get_session_factory
from clauseguard.db.models import Document
from clauseguard.ask.answer import normalize_for_verification, strip_markdown, QUOTE_RE, verify_grounding
from clauseguard.ask.retrieval import retrieve_evidence

Session = get_session_factory()
session = Session()
doc = session.query(Document).filter(Document.original_filename == 'clean_consulting_agreement.pdf').first()

with open('../docs/ask_live_results.json', 'r', encoding='utf-8') as f:
    live = json.load(f)

ans_item = next(r for r in live['clean_consulting_agreement.pdf']['results'] if r['category'] == 'payment terms')
ans_text = ans_item['answer']
print('ANSWER TEXT:\n', ans_text)

norm_answer = normalize_for_verification(ans_text)
quotes = QUOTE_RE.findall(norm_answer)
print('QUOTES EXTRACTED:', quotes)

ret = retrieve_evidence(doc.id, 'What are the payment terms?', session=session)
combined_context = '\n'.join([f"{c.heading or ''} {c.text}" for c in ret.chunks])
norm_context = normalize_for_verification(combined_context)
norm_context_lower = strip_markdown(norm_context).lower()

for q in quotes:
    q_norm = normalize_for_verification(q).strip().lower()
    pos = norm_context_lower.find(q_norm)
    print(f'Quote: {repr(q)}')
    print(f'  Normalized Quote: {repr(q_norm)}')
    print(f'  Match position in context: {pos} to {pos + len(q_norm)}')
    if pos != -1:
        span = norm_context[pos:pos+len(q_norm)]
        print(f'  Matched source span: {repr(span)}')
    else:
        print('  NOT FOUND!')

v_res = verify_grounding(ans_text, ret.chunks)
print('Verifier is_grounded:', v_res.is_grounded, 'warnings:', v_res.warnings)
