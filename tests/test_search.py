from marketrag.retrieval.search import rrf, tokenize


def test_tokenize_keeps_numbers_and_drops_stopwords():
    assert tokenize("What was the book value per share? 126.99") == [
        "book", "value", "per", "share", "126.99"]


def test_rrf_prefers_chunks_ranked_by_both_lists():
    a, b, c = {"id": 1}, {"id": 2}, {"id": 3}
    assert rrf([[a, b], [c, b]])[0]["id"] == 2
