from marketrag.generation.prompt import build_messages


def test_build_messages_numbers_sources():
    chunks = [{"ticker": "AAPL", "form_type": "10-K", "fiscal_year": 2026, "content": "Risk text."}]
    msgs = build_messages("What are the risks?", chunks)
    assert msgs[0]["role"] == "system"
    assert "[1] (AAPL 10-K 2026)" in msgs[1]["content"]
    assert "What are the risks?" in msgs[1]["content"]
