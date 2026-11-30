# PROJECT.md

## Goal
Build a local RAG system that answers questions about public company filings and macro indicators with cited sources, then evolve it into an agentic system. Demonstrates GenAI engineering: ingestion, retrieval, evaluation, agents, MCP.

## Data sources (all free and public)
- SEC EDGAR: 10-K and 10-Q filings for 5-10 companies (start with 3). Note: SEC requires a descriptive User-Agent header with contact email and limits requests to 10/sec.
- FRED (St. Louis Fed): macro series such as fed funds rate, CPI, unemployment. Free API key.

## Scope (v1)
- In: ingest filings, chunk, embed, store, retrieve, answer with citations, API, simple UI, evaluation.
- Out for v1: real-time prices, trading, user accounts, fine-tuning.

## Example questions
- "What were the main risk factors Apple reported in its latest 10-K?"
- "How did JPMorgan describe its credit loss provisions this year vs last year?"
- "Compare the liquidity discussion in two banks' latest 10-Qs."
- (agentic) "How might the current fed funds rate affect the interest income discussed in Bank X's filing?"

## Success criteria
- 30 test Q&A pairs with expected sources.
- Retrieval hit rate@5 >= 80%.
- Answers always include citations; says "not found in the documents" when context is insufficient.
- One-command local startup with docker compose.
- README with architecture diagram, eval table, demo GIF.

## Disclaimer
Educational project. Not financial advice.
