import re
from dataclasses import dataclass

COMPANIES = {
    "AAPL": r"\bapple\b|\baapl\b",
    "JPM": r"\bjp\s?morgan|\bjpm\b",
    "GS": r"\bgoldman\b|(?-i:\bGS\b)",
}
ANNUAL = re.compile(
    r"\bfiscal (?:year )?(?:19|20)\d\d\b|\bfull[- ]year\b|\bfor the year\b|\byear ended\b"
    r"|\b10-k\b|\bannual report\b|\bat the end of (?:19|20)\d\d\b|\byear[- ]end\b"
    r"|\b(?:in|for|during) (?:19|20)\d\d\b",
    re.I,
)
QUARTER = re.compile(
    r"\bquarter(?:ly|s)?\b|\bnine months\b|\bsix months\b|\bthree months\b"
    r"|\b10-q\b|\bq[1-4]\b|\byear[- ]to[- ]date\b|\bfirst half\b",
    re.I,
)


@dataclass
class Route:
    tickers: list[str] | None
    form_type: str | None


def route(question: str) -> Route:
    tickers = [t for t, pat in COMPANIES.items() if re.search(pat, question, re.I)]
    annual, quarterly = bool(ANNUAL.search(question)), bool(QUARTER.search(question))
    if annual and not quarterly:
        form = "10-K"
    elif quarterly and not annual:
        form = "10-Q"
    else:
        form = None  # no cue, or conflicting cues: don't filter
    return Route(tickers or None, form)
