import json
import os
from datetime import datetime
from pathlib import Path

import ollama
import psycopg
from dotenv import load_dotenv
from pgvector import Vector
from pgvector.psycopg import register_vector

load_dotenv()
DB_URL = os.environ["DATABASE_URL"]
client = ollama.Client(host=os.environ["OLLAMA_HOST"])
MODEL = os.environ["EMBED_MODEL"]
CHUNKS = Path("data/processed/chunks.jsonl")
BATCH = 32

SCHEMA = """
DROP TABLE IF EXISTS chunks;
CREATE TABLE chunks (
  id          BIGSERIAL PRIMARY KEY,
  company     TEXT,
  ticker      TEXT,
  form_type   TEXT,
  fiscal_year INT,
  report_date TEXT,
  section     TEXT,
  source_url  TEXT,
  content     TEXT NOT NULL,
  embedding   VECTOR(768)
);
"""

INSERT = """
INSERT INTO chunks (company, ticker, form_type, fiscal_year, report_date,
                    section, source_url, content, embedding)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""


def header(r: dict) -> str:
    d = datetime.strptime(r["report_date"], "%Y-%m-%d").strftime("%B %d, %Y")
    return f"{r['company']} ({r['ticker']}) {r['form_type']} for the period ended {d}."


def embed_batch(texts: list[str]) -> list[list[float]]:
    # nomic-embed-text expects a task prefix; "search_document: " for stored text
    resp = client.embed(model=MODEL, input=[f"search_document: {t}" for t in texts])
    return resp["embeddings"]


def main() -> None:
    records = [json.loads(line) for line in CHUNKS.open()]
    print(f"Embedding {len(records)} chunks...")

    with psycopg.connect(DB_URL, autocommit=True) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute(SCHEMA)
        register_vector(conn)

        for i in range(0, len(records), BATCH):
            batch = records[i:i + BATCH]
            vectors = embed_batch([f"{header(r)}\n{r['content']}" for r in batch])
            rows = [
                (r["company"], r["ticker"], r["form_type"], r["fiscal_year"],
                 r["report_date"], r["section"], r["source_url"], r["content"], Vector(v))
                for r, v in zip(batch, vectors)
            ]
            with conn.cursor() as cur:
                cur.executemany(INSERT, rows)
            print(f"{min(i + BATCH, len(records))}/{len(records)}", end="\r")

        print("\nBuilding HNSW index...")
        conn.execute("CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops)")
    print("Done.")


if __name__ == "__main__":
    main()
