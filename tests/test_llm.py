from marketrag.generation import llm


def test_no_chunks_skips_llm(monkeypatch):
    monkeypatch.setattr(llm, "search", lambda *a, **k: [])

    def boom(*a, **k):
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(llm.client, "chat", boom)
    result = llm.answer("What is Tesla's liquidity?", ticker="TSLA")
    assert result["answer"] == "Not found in the documents."
    assert result["sources"] == []
