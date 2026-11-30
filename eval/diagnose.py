"""Show where the correct chunk ranks before and after reranking.

Usage: PYTHONPATH=src python -m eval.diagnose eval/holdout_questions.jsonl o06 o10
"""
import json
import sys

from eval.run import matches
from marketrag.retrieval.rerank import rerank
from marketrag.retrieval.route import route
from marketrag.retrieval.search import vector_search

DEPTH = 100

path, ids = sys.argv[1], set(sys.argv[2:])
for line in open(path):
    q = json.loads(line)
    if q["id"] not in ids:
        continue
    r = route(q["question"])
    cands = vector_search(q["question"], DEPTH, r.tickers, None, r.form_type)
    vec_rank = next((i for i, c in enumerate(cands, 1) if matches(c, q)), None)
    reranked = rerank(q["question"], cands[:20], k=20)
    rr_rank = next((i for i, c in enumerate(reranked, 1) if matches(c, q)), None)
    print(f"{q['id']} route={r.tickers} {r.form_type} | vector rank (of {DEPTH}): {vec_rank} "
          f"| rerank rank (of top 20): {rr_rank}")
