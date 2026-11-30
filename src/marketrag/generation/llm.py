import os
import sys

import ollama
from dotenv import load_dotenv

from marketrag.generation.prompt import build_messages
from marketrag.retrieval.route import route
from marketrag.retrieval.search import search

load_dotenv()
client = ollama.Client(host=os.environ["OLLAMA_HOST"])
MODEL = os.environ["LLM_MODEL"]
NOT_FOUND = "Not found in the documents."


def answer(question: str, k: int = 5, ticker: str | None = None,
           year: int | None = None, form_type: str | None = None) -> dict:
    r = route(question)
    tickers = [ticker] if ticker else r.tickers  # an explicit filter from the caller wins
    form = form_type or r.form_type
    used = {"tickers": tickers, "form_type": form}
    chunks = search(question, k=k, ticker=tickers, year=year, form_type=form)
    if not chunks:
        return {"answer": NOT_FOUND, "sources": [], "route": used}
    resp = client.chat(
        model=MODEL,
        messages=build_messages(question, chunks),
        options={"temperature": 0, "num_ctx": 8192},
    )
    return {"answer": resp["message"]["content"], "sources": chunks, "route": used}


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What are Apple's main risk factors?"
    result = answer(question)
    print(f"\nroute: {result['route']}\n\n" + result["answer"] + "\n\nSources:")
    for i, c in enumerate(result["sources"], 1):
        print(f"[{i}] {c['ticker']} {c['form_type']} {c['fiscal_year']} - {c['source_url']}")
