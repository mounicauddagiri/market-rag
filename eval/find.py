import json
import sys

term = " ".join(sys.argv[1:]).lower()
shown = 0
for line in open("data/processed/chunks.jsonl"):
    c = json.loads(line)
    i = c["content"].lower().find(term)
    if i >= 0:
        print(f"{c['ticker']} {c['form_type']} {c['fiscal_year']}: "
              f"...{c['content'][max(0, i - 120):i + 200]}...\n")
        shown += 1
        if shown >= 8:
            break
