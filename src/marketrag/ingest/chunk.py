import json
from pathlib import Path

from marketrag.ingest.parse import parse_filing

RAW = Path("data/raw")
OUT = Path("data/processed")
CHUNK_WORDS = 350
OVERLAP_WORDS = 40
MIN_WORDS = 30
TABLE_TAG = "[Table columns:"


def n_words(s: str) -> int:
    return len(s.split())


def chunk_section(text: str) -> list[str]:
    """Split a section into chunks of whole lines. A chunk that starts inside a
    table gets that table's column header repeated at the top."""
    items: list[tuple[str, str | None]] = []  # (line, table header in effect)
    header = None
    for ln in text.split("\n"):
        if ln.startswith("▸H"):
            header = ln[2:].strip() or None
            if header:
                items.append((f"{TABLE_TAG} {header}]", header))
        elif ln.startswith("▸ "):
            items.append((ln[2:], header))
        else:
            header = None
            words = ln.split()
            for i in range(0, len(words), CHUNK_WORDS):  # split giant lines
                items.append((" ".join(words[i:i + CHUNK_WORDS]), None))

    chunks: list[str] = []

    def emit(buf: list[tuple[str, str | None]]) -> None:
        lines = [line for line, _ in buf]
        first_line, first_header = buf[0]
        if first_header and not first_line.startswith(TABLE_TAG):
            lines.insert(0, f"{TABLE_TAG} {first_header}]")
        piece = "\n".join(lines)
        if n_words(piece) >= MIN_WORDS:
            chunks.append(piece)

    buf: list[tuple[str, str | None]] = []
    count = 0
    for item in items:
        w = n_words(item[0])
        if buf and count + w > CHUNK_WORDS:
            emit(buf)
            keep, kept = [], 0
            for prev in reversed(buf):  # carry a small overlap into the next chunk
                pw = n_words(prev[0])
                if kept + pw > OVERLAP_WORDS:
                    break
                keep.insert(0, prev)
                kept += pw
            buf, count = keep, kept
        buf.append(item)
        count += w
    if buf:
        emit(buf)
    return chunks


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((RAW / "manifest.json").read_text())
    total = 0
    with (OUT / "chunks.jsonl").open("w") as f:
        for meta in manifest:
            count = 0
            for section, text in parse_filing(RAW / meta["file"]):
                for piece in chunk_section(text):
                    record = {
                        "ticker": meta["ticker"],
                        "company": meta["company"],
                        "form_type": meta["form_type"],
                        "fiscal_year": int(meta["report_date"][:4]),
                        "report_date": meta["report_date"],
                        "section": section,
                        "source_url": meta["source_url"],
                        "content": piece,
                    }
                    f.write(json.dumps(record) + "\n")
                    count += 1
            print(f"{meta['file']}: {count} chunks")
            total += count
    print(f"Total: {total} chunks")


if __name__ == "__main__":
    main()
