import os
from functools import lru_cache

RERANK_MODEL = os.environ.get("RERANK_MODEL", "BAAI/bge-reranker-base")


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import CrossEncoder  # loaded only when reranking is on
    return CrossEncoder(RERANK_MODEL, max_length=512)


def passage(c: dict) -> str:
    return f"{c['company']} {c['form_type']} {c['fiscal_year']}\n{c['content']}"


def rerank(question: str, chunks: list[dict], k: int, model=None) -> list[dict]:
    """Re-score candidates with a cross-encoder and keep the best k."""
    if not chunks:
        return []
    m = model or _model()
    scores = m.predict([(question, passage(c)) for c in chunks])
    ranked = sorted(zip(chunks, scores), key=lambda x: -x[1])
    return [dict(c, score=float(s)) for c, s in ranked[:k]]
