# PROGRESS.md

Update at the end of every session.

## Current status
Phase 2. Repo rebuilt on the new MacBook on 2026-11-30 (old Mac was erased before the last commits were pushed). Code restored from the "Building a RAG pipeline" chat. Hybrid search (BM25 + vector, RRF) is in place; deciding whether to keep it as the default.

## Done
- Project planned; context docs created.
- EDGAR download, table-aware parsing/chunking, contextual-header embeddings, pgvector index.
- Query router (company + 10-K/10-Q filter), grounded generation with citations, FastAPI `/ask` and `/ingest`.
- Eval: easy set (30), hard set (19), held-out set (16).

## Next step
Re-download, chunk and embed on the new Mac, then run the held-out set in both modes:
`SEARCH_MODE=vector` and `SEARCH_MODE=hybrid`. Keep hybrid only if held-out hit@5 and keyword rate rise clearly (0.58 -> 0.75+) and the hard set stays within ~0.1.

## Open questions / blockers
- h18 ("good price to buy JPM stock") sometimes drifts instead of refusing; add an advice/prediction refusal rule.
- Build a third, sealed eval set for final README numbers (held-out set is now a dev set).

## Known issues
- JPM section labels wrong (parser matches the cross-reference index). Fix in Phase 2.
- Top-5 sometimes includes boilerplate chunks. Reranking in Phase 2.

## Experiment log (hard set: 15 answerable + 4 refusal questions)
| Run | Change | hit@5 | keyword | Notes |
|---|---|---|---|---|
| B1 | contextual headers on embeddings | 0.60 | 0.40 | 7 confidently wrong answers |
| B2 | table-aware chunking (column headers on table chunks) | 0.80 | 0.80 | biggest gain |
| B3 | query router (company + 10-K/10-Q filter) | 0.93 | 0.80 | fixed h01; h16 misread units |
| B4 | prompt rules for periods and units | 0.93 | 0.80 | correct refusal 1.0, citations 1.0 |
| B5 | table captions in headers | 0.80 | 0.67 | REVERTED: 3 regressions, 1 gain |
| H1 | hybrid search (BM25 + vector, RRF) | 0.87 | 0.80 | hard set only; held-out run pending |

Held-out set with B4 (vector): hit@5 0.58, keyword 0.50, false refusal 0.50.

## Decisions log
- 2026-11-12: Dataset = SEC EDGAR filings + FRED macro. Local stack with Ollama + pgvector.
- 2026-11-30: Repo rebuilt after losing unpushed work. Always push after committing.
- 2026-11-30: Default search mode set to vector; hybrid parked after held-out runs hung.
- 2026-11-30: Cross-encoder reranking (bge-reranker-base, top 20 -> 5) on by default. Hard 0.87/0.80, held-out 0.75/0.75 (was 0.58/0.50).
- 2026-11-30: R2 = rerank fused with vector order (RRF), pool 30. Hard 1.00/0.87, held-out 0.75/0.67 (o07 row misread by LLM). Added eval/diagnose.py.
- 2026-11-30: Router treats "in/for/during <year>" as full-year (10-K). Hard 1.00/0.80 (h05 flipped to "Not found... However" - LLM variance), held-out 0.75/0.67.
- 2026-12-01: REVERTED split-chunk-at-each-table (3,639 chunks): held-out 0.75 -> 0.67 hit, did not fix o06/o08.
- 2026-12-01: R3 = hybrid (BM25 + vector) + rerank fused, now default. Hard 1.00/0.93, false refusal 0.00; held-out 0.83/0.75, false refusal 0.08. Fixed o06, o08.
