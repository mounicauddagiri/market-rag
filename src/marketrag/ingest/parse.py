import re
import warnings
from pathlib import Path

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

USE_CAPTIONS = False  # experiment B5: hurt retrieval, see docs/PROGRESS.md

ITEM_RE = re.compile(r"^(item\s+\d+[a-c]?)\.?\s*(.*)$", re.I)
NUM_RE = re.compile(r"^\(?\s*\$?\s*[\d,]+(?:\.\d+)?\s*\)?%?$")
YEAR_RE = re.compile(r"^(?:19|20)\d\d$")
PERIOD_RE = re.compile(
    r"\b(?:19|20)\d\d\b|\b(?:January|February|March|April|May|June|July|"
    r"August|September|October|November|December)\b",
    re.I,
)


def is_data_row(cells: list[str]) -> bool:
    return any(NUM_RE.match(c) and not YEAR_RE.match(c) for c in cells)


def format_table(rows: list[list[str]]) -> str:
    """Leading header rows (years, periods) become one '▸H' line; other rows become '▸ ' lines."""
    n = 0
    while n < min(4, len(rows)) and not is_data_row(rows[n]):
        n += 1
    header = " ; ".join(" | ".join(r) for r in rows[:n])
    body = rows[n:]
    if not PERIOD_RE.search(header):
        header, body = "", rows
    return "\n".join(["▸H " + header[:300]] + ["▸ " + " | ".join(r) for r in body])


def last_sentence(text: str, limit: int = 250) -> str:
    parts = re.split(r"(?<=[.:?!])\s+", text.strip())
    return parts[-1][-limit:] if parts else ""


def add_captions(lines: list[str]) -> list[str]:
    """Add the sentence just before a table to that table's header marker."""
    out: list[str] = []
    caption, after_text = "", False
    for ln in lines:
        if ln.startswith("▸H"):
            header = ln[2:].strip()
            if header and after_text and len(caption.split()) >= 6:
                header = f"{header} (context: {caption})"
            out.append("▸H " + header)
            after_text = False
        elif ln.startswith("▸ "):
            out.append(ln)
            after_text = False
        else:
            out.append(ln)
            caption, after_text = last_sentence(ln), True
    return out


def parse_filing(path: Path) -> list[tuple[str, str]]:
    """Return a list of (section, text) pairs for one filing."""
    soup = BeautifulSoup(path.read_bytes(), "lxml")

    for tag in soup(["script", "style", "ix:header"]):
        tag.decompose()

    for table in soup.find_all("table"):
        rows = []
        for tr in table.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            cells = [c for c in cells if c and c not in {"$", "%", ")"}]
            if cells:
                rows.append(cells)
        table.replace_with(soup.new_string("\n" + format_table(rows) + "\n"))

    text = soup.get_text("\n").replace("\xa0", " ")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.split("\n")]
    lines = [ln for ln in lines if ln]
    if USE_CAPTIONS:
        lines = add_captions(lines)

    sections: list[tuple[str, list[str]]] = [("Preamble", [])]
    for ln in lines:
        m = ITEM_RE.match(ln)
        if m and len(ln) < 120:
            sections.append((f"{m.group(1).title()}. {m.group(2)}".strip(), []))
        else:
            sections[-1][1].append(ln)

    return [(name, "\n".join(body)) for name, body in sections if body]
