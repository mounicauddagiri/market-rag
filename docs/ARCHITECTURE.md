# ARCHITECTURE.md

## Pipeline
```
EDGAR / FRED -> download -> parse -> chunk -> embed (Ollama) -> pgvector
                                                                  |
User question -> embed query -> top-k search -> prompt -> llama3.1 -> answer + citations
```

## Components
| Component | Responsibility |
|---|---|
| `ingest/download.py` | Fetch filings from EDGAR into `data/raw/` |
| `ingest/parse.py` | Extract clean text and section names (Item 1A, Item 7, ...) |
| `ingest/chunk.py` | ~500-token chunks, ~50 overlap, keep metadata |
| `ingest/embed.py` | Call Ollama embeddings |
| `retrieval/store.py` | pgvector read/write |
| `retrieval/search.py` | Top-k similarity search (hybrid + rerank later) |
| `generation/prompt.py` | Build prompt from retrieved chunks |
| `generation/llm.py` | Call Ollama chat |
| `api/main.py` | FastAPI: `/ingest`, `/ask`, `/health` |

## Database schema (v1)
```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (
  id          BIGSERIAL PRIMARY KEY,
  company     TEXT,
  ticker      TEXT,
  form_type   TEXT,        -- 10-K, 10-Q
  fiscal_year INT,
  section     TEXT,
  page        INT,
  source_url  TEXT,
  content     TEXT NOT NULL,
  embedding   VECTOR(768)  -- nomic-embed-text dimension
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);
```

## Key decisions
- Local-first (Ollama, Docker) so it is free and reproducible.
- Metadata on every chunk enables filtering (company, year) and citations.
- Prompt rule: answer only from context; cite `[company form year section]`; otherwise say not found.

## Later extensions
Hybrid search (Postgres full-text + vectors), cross-encoder reranking, LangGraph agent (retrieve, rewrite query, retry), FRED tool, Langfuse tracing, MCP server, optional AWS Bedrock variant.
