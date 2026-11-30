# CLAUDE.md

Context for Claude (claude.ai Project and Claude Code in VS Code). Read this first.

## Project
MarketRAG: a local-first RAG and agentic Q&A system over public financial filings (SEC EDGAR 10-K/10-Q) and macro data (FRED). Portfolio project for GenAI / Agentic AI software engineer roles. See PROJECT.md, ARCHITECTURE.md, ROADMAP.md.

## Owner
Mounica. Full-stack engineer (Java, Spring Boot, Angular, Python, AWS). New to RAG and agents; learning by building. Explain new concepts briefly, then show code.

## Stack
- Python 3.11+, FastAPI, Pydantic
- Ollama: `nomic-embed-text` (embeddings), `llama3.1` (generation)
- PostgreSQL + pgvector (Docker via Colima on macOS)
- Frontend: Angular (later phase)
- Later: LangGraph, Langfuse, Ragas, MCP server

## Repo layout
```
market-rag/
  CLAUDE.md
  docs/            PROJECT.md, ARCHITECTURE.md, ROADMAP.md, PROGRESS.md
  data/raw/        downloaded filings (gitignored)
  src/marketrag/   ingest/, retrieval/, generation/, api/
  tests/
  eval/            test questions + results
  docker-compose.yml
```

## Working rules for Claude
- Guide step by step; one step at a time; confirm before moving on.
- Give one solution, not multiple options, unless asked.
- Keep answers short; elaborate only when asked.
- Small, testable changes. Add or update a test with each feature.
- Never commit secrets; use `.env` (gitignored) and `.env.example`.
- Update docs/PROGRESS.md at the end of each session.

## Commands
- Start DB: `colima start && docker compose up -d`
- Run API: `uvicorn marketrag.api.main:app --reload`
- Tests: `pytest`
- Eval: `python -m eval.run`
