from marketrag.ingest.chunk import chunk_section
from marketrag.ingest.parse import add_captions, format_table


def test_format_table_keeps_year_header():
    rows = [["2026", "2025", "2024"],
            ["Repurchases of common stock", "( 86,390 )", "( 90,711 )", "( 94,949 )"]]
    out = format_table(rows).split("\n")
    assert out[0] == "▸H 2026 | 2025 | 2024"
    assert out[1].startswith("▸ Repurchases")


def test_chunk_starting_inside_table_gets_header():
    rows = "\n".join(f"▸ Item {i} | ( {i},000 ) | ( {i},500 )" for i in range(400))
    chunks = chunk_section("▸H 2026 | 2025\n" + rows)
    assert len(chunks) > 1
    assert all(c.startswith("[Table columns: 2026 | 2025]") for c in chunks)


def test_caption_added_from_preceding_sentence():
    lines = ["The firm paid dividends. The table below presents information about GS Bank USA's risk-based capital ratios.",
             "▸H $ in millions | Standardized | Advanced ; As of September 2026",
             "▸ CET1 capital ratio | 12.0 | 15.9"]
    out = add_captions(lines)
    assert out[1].startswith("▸H $ in millions")
    assert "GS Bank USA's risk-based capital ratios" in out[1]


def test_no_caption_when_table_follows_table():
    lines = ["▸H 2026 | 2025", "▸ Revenue | 1 | 2", "▸H 2026 | 2025", "▸ Cost | 3 | 4"]
    assert add_captions(lines)[2] == "▸H 2026 | 2025"
