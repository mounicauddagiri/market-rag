import os
import re
import sys

import numpy as np
import ollama
import psycopg
from dotenv import load_dotenv
from pgvector import Vector
from pgvector.psycopg import register_vector
from rank_bm25 import BM25Okapi

from marketrag.retrieval.rerank import rerank
from marketrag.retrieval.route import route

load_dotenv()
DB_URL = os.environ["DATABASE_URL"]
client = ollama.Client(host=os.environ["OLLAMA_HOST"])
MODEL = os.environ["EMBED_MODEL"]
MODE = os.environ.get("SEARCH_MODE", "hybrid")  # "hybrid" or "vector"
POOL = 30    # candidates taken from each ranker before fusion / reranking
RERANK = os.environ.get("RERANK", "1") == "1"
RRF_K = 60

COLUMNS = "id, company, ticker, form_type, fiscal_year, section, source_url, content"

VECTOR_SQL = f"""
SELECT {COLUMNS}, 1 - (embedding <=> %(q)s) AS score
FROM chunks
WHERE (%(tickers)s::text[] IS NULL OR ticker = ANY(%(tickers)s))
  AND (%(form)s::text IS NULL OR form_type = %(form)s)
  AND (%(year)s::int IS NULL OR fiscal_year = %(year)s)
ORDER BY embedding <=> %(q)s
LIMIT %(n)s
"""

STOP = {"the", "a", "an", "of", "in", "on", "at", "for", "to", "and", "or", "is", "was",
        "were", "are", "what", "how", "much", "many", "did", "does", "do", "its", "it",
        "by", "with", "from", "that", "this", "as", "be", "has", "have", "had", "than",
        "which", "who", "when", "where", "about", "into", "over"}
TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.,][0-9]+)*")


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOP]


_index: dict = {}


def reset_index() -> None:
    _index.clear()


def _load_index() -> None:
    if _index:
        return
    with psycopg.connect(DB_URL) as conn:
        with conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
            cur.execute(f"SELECT {COLUMNS} FROM chunks ORDER BY id")
            docs = cur.fetchall()
    _index["docs"] = docs
    _index["bm25"] = BM25Okapi([tokenize(d["content"]) for d in docs])


def vector_search(question, n, tickers, year, form_type) -> list[dict]:
    resp = client.embed(model=MODEL, input=[f"search_query: {question}"])
    qvec = Vector(resp["embeddings"][0])
    with psycopg.connect(DB_URL) as conn:
        register_vector(conn)
        with conn.cursor(row_factory=psycopg.rows.dict_row) as cur:
            cur.execute(VECTOR_SQL, {"q": qvec, "n": n, "tickers": tickers,
                                     "form": form_type, "year": year})
            return cur.fetchall()


def keyword_search(question, n, tickers, year, form_type) -> list[dict]:
    _load_index()
    docs = _index["docs"]
    scores = _index["bm25"].get_scores(tokenize(question))
    out = []
    for i in np.argsort(-scores):
        if scores[i] <= 0:
            break
        d = docs[i]
        if tickers and d["ticker"] not in tickers:
            continue
        if form_type and d["form_type"] != form_type:
            continue
        if year and d["fiscal_year"] != year:
            continue
        out.append(dict(d, score=float(scores[i])))
        if len(out) >= n:
            break
    return out


def rrf(rankings: list[list[dict]], k: int = RRF_K) -> list[dict]:
    """Reciprocal rank fusion: a chunk scores higher the better it ranks in each list."""
    fused: dict[int, dict] = {}
    for ranking in rankings:
        for rank, row in enumerate(ranking, 1):
            entry = fused.setdefault(row["id"], dict(row, score=0.0))
            entry["score"] += 1.0 / (k + rank)
    return sorted(fused.values(), key=lambda r: -r["score"])


def search(question: str, k: int = 5, ticker: str | list[str] | None = None,
           year: int | None = None, form_type: str | None = None) -> list[dict]:
    tickers = [ticker] if isinstance(ticker, str) else ticker
    n = POOL if RERANK else k
    if MODE == "hybrid":
        vec = vector_search(question, POOL, tickers, year, form_type)
        kw = keyword_search(question, POOL, tickers, year, form_type)
        candidates = rrf([vec, kw])[:max(n, k)]
    else:
        candidates = vector_search(question, n, tickers, year, form_type)
    if not RERANK:
        return candidates[:k]
    # Blend reranker order with retrieval order: the reranker underrates dense
    # number tables, so a chunk ranked first by vector search must not sink to 12th.
    reranked = rerank(question, candidates, len(candidates))
    return rrf([candidates, reranked])[:k]


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What are Apple's main risk factors?"
    r = route(question)
    print(f"mode={MODE} rerank={RERANK} route: tickers={r.tickers} form_type={r.form_type}")
    for i, row in enumerate(search(question, ticker=r.tickers, form_type=r.form_type), 1):
        print(f"\n[{i}] {row['ticker']} {row['form_type']} {row['fiscal_year']} | "
              f"{row['section']} | score={row['score']:.3f}")
        print(row["content"][:300].replace("\n", " ") + "...")
