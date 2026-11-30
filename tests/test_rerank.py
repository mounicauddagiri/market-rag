from marketrag.retrieval.rerank import rerank


class FakeModel:
    def predict(self, pairs):
        return [1.0 if "dividends" in p[1] else 0.0 for p in pairs]


def chunk(i, text):
    return {"id": i, "company": "Apple Inc.", "form_type": "10-K", "fiscal_year": 2026, "content": text}


def test_rerank_moves_best_match_to_top_and_keeps_k():
    chunks = [chunk(1, "website boilerplate"), chunk(2, "risk factors"), chunk(3, "Payments for dividends | ( 15,721 )")]
    out = rerank("How much did Apple pay in dividends?", chunks, k=2, model=FakeModel())
    assert out[0]["id"] == 3
    assert len(out) == 2


def test_rerank_empty():
    assert rerank("anything", [], k=5, model=FakeModel()) == []
