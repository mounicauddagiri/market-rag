# ROADMAP.md

Check off items as done. Work top to bottom.

## Phase 0: Setup
- [x] Create Claude Project "Market RAG" and upload these docs
- [x] Install Claude Code extension in VS Code; open repo
- [x] Colima + Docker running; Postgres with pgvector up
- [x] Ollama installed; models pulled
- [x] Git repo + `.gitignore` + `.env.example`

## Phase 1: Core RAG
- [x] Download 3 companies' 10-K/10-Q from EDGAR
- [x] Parse and chunk with metadata
- [x] Embed and index into pgvector
- [x] Retrieve top-5
- [x] Generate cited answers
- [x] FastAPI `/ingest` and `/ask`
- [x] 30 test questions; baseline eval numbers

## Phase 2: Quality
- [ ] Hybrid search + reranking; before/after eval table (hybrid built, decision pending)
- [x] Metadata filters (company, year)
- [ ] Tracing with Langfuse

## Phase 3: UI and packaging
- [ ] Angular chat UI with clickable citations
- [ ] docker-compose for everything
- [ ] README, architecture diagram, demo GIF

## Phase 4: Agentic
- [ ] LangGraph agent: decide to retrieve, rewrite query, retry
- [ ] FRED tool for macro data
- [ ] Guardrails: prompt-injection tests, "not found" behavior

## Phase 5: MCP
- [ ] Expose retrieval as an MCP server; use from Claude
- [ ] Blog post or write-up
