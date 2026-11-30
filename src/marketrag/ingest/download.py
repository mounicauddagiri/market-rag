import json
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()
UA = os.environ["SEC_USER_AGENT"]
RAW = Path("data/raw")

COMPANIES = {
    "AAPL": ("Apple Inc.", 320193),
    "JPM": ("JPMorgan Chase & Co.", 19617),
    "GS": ("Goldman Sachs Group Inc.", 886982),
}
WANT = {"10-K": 1, "10-Q": 2}  # latest 1 annual, latest 2 quarterly


def get(client: httpx.Client, url: str) -> httpx.Response:
    time.sleep(0.2)  # SEC limit: 10 requests/second
    r = client.get(url)
    r.raise_for_status()
    return r


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = []
    with httpx.Client(headers={"User-Agent": UA}, timeout=60, follow_redirects=True) as client:
        for ticker, (name, cik) in COMPANIES.items():
            url = f"https://data.sec.gov/submissions/CIK{cik:010d}.json"
            recent = get(client, url).json()["filings"]["recent"]
            counts = {form: 0 for form in WANT}
            for i, form in enumerate(recent["form"]):
                if form not in WANT or counts[form] >= WANT[form]:
                    continue
                counts[form] += 1
                accession = recent["accessionNumber"][i].replace("-", "")
                doc = recent["primaryDocument"][i]
                report_date = recent["reportDate"][i]
                doc_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{doc}"
                path = RAW / f"{ticker}_{form}_{report_date}.html"
                path.write_bytes(get(client, doc_url).content)
                manifest.append({
                    "ticker": ticker, "company": name, "form_type": form,
                    "report_date": report_date, "source_url": doc_url, "file": path.name,
                })
                print(f"Saved {path.name}")
    (RAW / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
