from fastapi.testclient import TestClient

from marketrag.api import main


def test_not_found_returns_no_sources(monkeypatch):
    monkeypatch.setattr(
        main, "answer",
        lambda *a, **k: {"answer": "Not found in the documents.", "sources": [{}]},
    )
    r = TestClient(main.app).post("/ask", json={"question": "Tesla revenue?"})
    assert r.status_code == 200
    assert r.json()["sources"] == []
