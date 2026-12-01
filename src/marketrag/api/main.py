from fastapi import BackgroundTasks, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from marketrag.generation.llm import answer
from marketrag.ingest import chunk, embed
from marketrag.retrieval.search import reset_index

app = FastAPI(title="MarketRAG")
app.add_middleware(  # let the Angular dev server call the API
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
ingest_state = {"status": "idle"}


class AskRequest(BaseModel):
    question: str = Field(min_length=3)
    k: int = Field(5, ge=1, le=10)
    ticker: str | None = None
    year: int | None = None


class Source(BaseModel):
    id: int
    ticker: str
    company: str
    form_type: str
    fiscal_year: int
    section: str | None
    score: float
    source_url: str
    snippet: str


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    ticker = req.ticker.upper() if req.ticker else None
    result = answer(req.question, k=req.k, ticker=ticker, year=req.year)
    text = result["answer"].strip()
    if text.lower().startswith("not found"):
        return AskResponse(answer=text, sources=[])
    sources = [
        Source(
            id=i, ticker=c["ticker"], company=c["company"], form_type=c["form_type"],
            fiscal_year=c["fiscal_year"], section=c["section"], score=round(c["score"], 3),
            source_url=c["source_url"], snippet=c["content"][:300],
        )
        for i, c in enumerate(result["sources"], 1)
    ]
    return AskResponse(answer=text, sources=sources)


def run_ingest() -> None:
    ingest_state["status"] = "running"
    try:
        chunk.main()
        embed.main()
        reset_index()
        ingest_state["status"] = "done"
    except Exception as e:  # surface the failure through /ingest/status
        ingest_state["status"] = f"failed: {e}"


@app.post("/ingest", status_code=202)
def ingest(background: BackgroundTasks):
    if ingest_state["status"] == "running":
        return {"status": "already running"}
    background.add_task(run_ingest)
    return {"status": "started"}


@app.get("/ingest/status")
def ingest_status():
    return ingest_state
