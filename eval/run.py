import json
import re
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

from marketrag.generation.llm import answer

QUESTIONS = Path(sys.argv[1] if len(sys.argv) > 1 else "eval/questions.jsonl")
RESULTS = Path("eval/results")
CHUNKS = Path("data/processed/chunks.jsonl")
K = 5


def has_keyword(text: str, keywords: list[str]) -> bool:
    t = text.lower()
    return any(k.lower() in t for k in keywords)


def matches(c: dict, q: dict) -> bool:
    return (
        c["ticker"] == q["ticker"]
        and (not q.get("form_type") or c["form_type"] == q["form_type"])
        and (not q.get("fiscal_year") or c["fiscal_year"] == q["fiscal_year"])
        and has_keyword(c["content"], q["keywords"])
    )


def rate(values) -> float | None:
    values = list(values)
    return round(sum(values) / len(values), 2) if values else None


def check_coverage(questions: list[dict]) -> None:
    """Warn if no chunk in the corpus can possibly satisfy a question."""
    corpus = [json.loads(line) for line in CHUNKS.open()]
    for q in questions:
        if q["answerable"] and not any(matches(c, q) for c in corpus):
            print(f"WARNING {q['id']}: no {q['ticker']} chunk contains {q['keywords']}")


def main() -> None:
    questions = [json.loads(line) for line in QUESTIONS.open() if line.strip()]
    check_coverage(questions)

    rows = []
    for q in questions:
        start = time.time()
        res = answer(q["question"], k=K)
        text = res["answer"].strip()
        main = text.split("Evidence:")[0].strip()
        refused = main.lower().startswith("not found")
        row = {
            "id": q["id"], "question": q["question"], "answerable": q["answerable"],
            "answer": text, "refused": refused, "seconds": round(time.time() - start, 1),
            "route": res.get("route"),
        }
        if q["answerable"]:
            row["retrieval_hit"] = any(matches(c, q) for c in res["sources"])
            row["answer_has_keyword"] = (not refused) and has_keyword(main, q["keywords"])
            row["cited"] = bool(re.search(r"\[\d+\]", main))
        rows.append(row)
        print(f"{q['id']} hit={row.get('retrieval_hit')} refused={refused} {row['seconds']}s")

    ans = [r for r in rows if r["answerable"]]
    unans = [r for r in rows if not r["answerable"]]
    summary = {
        "retrieval_hit_rate@5": rate(r["retrieval_hit"] for r in ans),
        "answer_keyword_rate": rate(r["answer_has_keyword"] for r in ans),
        "citation_rate": rate(r["cited"] for r in ans if not r["refused"]),
        "false_refusal_rate": rate(r["refused"] for r in ans),
        "correct_refusal_rate": rate(r["refused"] for r in unans),
        "median_seconds": statistics.median(r["seconds"] for r in rows),
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = RESULTS / f"{QUESTIONS.stem}_{datetime.now():%Y%m%d_%H%M}.json"
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    print("\n=== Summary ===")
    for k, v in summary.items():
        print(f"{k}: {v}")
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
