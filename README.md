# MarketRAG

Ask questions about SEC filings and get answers with citations, using a pipeline that runs entirely on your laptop (Ollama + PostgreSQL/pgvector, no cloud APIs).

> "What was Goldman Sachs's book value per common share as of September 2026?"
> → **$372.64** [1], cited to GS 10-Q for the period ended September 30, 2026.

The corpus is 9 filings (latest 10-K and two 10-Qs each for Apple, JPMorgan Chase and Goldman Sachs), split into 3,078 chunks. When the answer is not in the filings, the system says **"Not found in the documents."** instead of guessing.

![MarketRAG demo: asking a question, then clicking a citation to see its source](docs/demo.gif)

## Architecture

```mermaid
flowchart LR
    subgraph Ingest
        A[SEC EDGAR] --> B[download.py]
        B --> C["parse.py<br/>HTML → text + tables"]
        C --> D["chunk.py<br/>table-aware chunks"]
        D --> E["embed.py<br/>nomic-embed-text"]
        E --> F[(Postgres + pgvector)]
    end
    subgraph Ask
        Q[Question] --> R["route.py<br/>company + 10-K/10-Q"]
        R --> S1[vector search]
        R --> S2[BM25 keyword search]
        S1 --> M[RRF fusion · top 30]
        S2 --> M
        M --> RR["cross-encoder rerank<br/>bge-reranker-base"]
        RR --> M2[fuse with retrieval order · top 5]
        M2 --> L["llama3.1<br/>grounded prompt"]
        L --> O[answer + citations]
    end
    F --> S1
    F --> S2
```

| Stage | What it does | Why |
|---|---|---|
| Table-aware chunking | Repeats each table's column header (years, periods) at the top of every chunk that starts inside the table | Without it the model could not tell which column was which year |
| Contextual headers | Prepends "Company (TICKER) 10-K for the period ended …" before embedding | Separates near-identical tables from different filings |
| Query router | Rule-based: detects company names and full-year vs. quarterly cues, then filters by ticker and form type | Stops a question about Apple from retrieving Goldman's "Apple Card" text |
| Hybrid search | Vector search + BM25, merged with reciprocal rank fusion | Exact phrases like "market capitalization" are found by keywords, not embeddings |
| Reranking | Cross-encoder re-scores the top 30, fused with the original order | Pure reranking demoted dense number tables; fusing keeps them |
| Grounded prompt | Answer only from passages, cite `[n]`, respect periods and units, refuse otherwise | Prevents answers made up from the model's own memory |

## Results

Each question asks for one specific figure from one filing. A **hit** means a chunk containing the expected figure was in the top 5. **Keyword** means the final answer contains the figure.

**Sealed test set**: 15 answerable + 5 should-refuse questions, written after development was finished and run once on the final pipeline.

| Metric | Score |
|---|---|
| Retrieval hit rate@5 | **1.00** |
| Answer correct (keyword) | **0.93** |
| Answers with citations | **1.00** |
| False refusals | **0.00** |
| Correct refusals | **1.00** |
| Median latency | 9.4 s (MacBook Air, 16 GB) |

The single miss: asked for JPMorgan's 2025 pre-provision profit, the model gave the *managed-basis* figure ($89.9B) instead of the reported one ($86.8B). JPMorgan publishes both.

### How we got there

Every change was measured on a hard development set (15 + 4 questions). Changes that didn't help were reverted.

| Run | Change | hit@5 | keyword |
|---|---|---|---|
| B1 | Baseline + contextual headers | 0.60 | 0.40 |
| B2 | Table-aware chunking | 0.80 | 0.80 |
| B3 | Query router | 0.93 | 0.80 |
| B4 | Prompt rules for periods and units | 0.93 | 0.80 |
| B5 | Table captions in headers | 0.80 | 0.67 ✗ reverted |
| R1 | Cross-encoder reranking | 0.87 | 0.80 |
| R2 | Rerank fused with retrieval order | 1.00 | 0.87 |
| C1 | New chunk at every table | 0.93 | 0.87 ✗ reverted (hurt held-out set) |
| **R3** | **Hybrid search + fused rerank** | **1.00** | **0.93** |

On a separate held-out set (12 + 4) that was later also used for tuning, R3 went from 0.58 → 0.83 hit@5 and 0.50 → 0.75 keyword compared with the B4 baseline.

## Quick start

Requirements: macOS or Linux, Python 3.11, Docker (Colima on macOS), [Ollama](https://ollama.com).

```bash
git clone https://github.com/mounicauddagiri/market-rag.git && cd market-rag
cp .env.example .env            # set SEC_USER_AGENT to "Your Name your@email"
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

docker compose up -d            # Postgres + pgvector
ollama pull nomic-embed-text && ollama pull llama3.1

export PYTHONPATH=src
python -m marketrag.ingest.download   # 9 filings from EDGAR
python -m marketrag.ingest.chunk
python -m marketrag.ingest.embed      # several minutes
pytest
```

### Or run everything with Docker

After the ingest steps above (the database volume is reused), start the API, UI and database with one command. Ollama stays on the host so it can use the GPU.

```bash
launchctl setenv OLLAMA_HOST 0.0.0.0:11434 && brew services restart ollama   # macOS: let containers reach Ollama
colima start --cpu 4 --memory 6
docker compose up -d --build
```

Then open http://localhost:4200 for the chat UI, or http://localhost:8000/docs for the API.

Ask a question from the command line:

```bash
python -m marketrag.generation.llm "What were Apple's diluted earnings per share in fiscal 2026?"
```

Or run the API and open http://localhost:8000/docs:

```bash
uvicorn marketrag.api.main:app --reload
```

```bash
curl -s localhost:8000/ask -H 'content-type: application/json' \
  -d '{"question": "What was JPMorgan'\''s net interest income in 2025?"}'
```

Run an evaluation:

```bash
python -m eval.run eval/sealed_questions.jsonl
python -m eval.diagnose eval/holdout_questions.jsonl o10   # where does the right chunk rank?
```

Options: `SEARCH_MODE=vector` turns off BM25, and `RERANK=0` turns off the cross-encoder.

## Project layout

```
src/marketrag/
  ingest/      download.py, parse.py, chunk.py, embed.py
  retrieval/   route.py, search.py, rerank.py
  generation/  prompt.py, llm.py
  api/         main.py  (FastAPI: /ask, /ingest, /health)
eval/          question sets, run.py, diagnose.py, find.py, results/
tests/         unit tests (no database or model needed)
docs/          project plan, architecture, roadmap, progress log
```

## Limitations

- **Small corpus.** 9 filings from 3 companies. The question sets are small (15–20 per set), so one question moves a score by about 0.07.
- **Keyword scoring is lenient.** It checks that the expected figure appears in the answer, not that every claim is right.
- **8B model.** llama3.1 sometimes reads the wrong row of a table, and its answers can vary between runs even at temperature 0.
- **Rule-based router.** Misses phrasings it has no rule for (e.g. "last year").
- **No live data.** Filings are downloaded once. Nothing here is financial advice.

## Roadmap

Next: Angular chat UI with clickable citations, Langfuse tracing, a LangGraph agent that rewrites queries and retries, a FRED macro-data tool, and an MCP server so Claude can query the index. See [docs/ROADMAP.md](docs/ROADMAP.md).

---

*Educational project. Not financial advice.*
