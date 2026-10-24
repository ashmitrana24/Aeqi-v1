import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

path = Path("docs/ask_live_results.json")
data = json.loads(path.read_text(encoding="utf-8"))

for doc, info in data.items():
    print(f"\n==========================================")
    print(f"FILE: {doc}")
    print(f"==========================================")
    for r in info["results"]:
        print(f"[{r['category']}] Q: {r['question']}")
        print(f"  Status: {r['status']} | Kind: {r['verification_kind']} | Verified: {r['verified']}")
        print(f"  Cited IDs: {r['cited_ids']}")
        print(f"  Cited Headings: {r['cited_headings']}")
        print(f"  Answer: {r['answer'][:120]}...")
        if r['notes']:
            print(f"  Notes: {r['notes']}")
        print()
