"""
Fetches daily UK 99p Kindle deals from KindofBook UK (https://uk.kindofbook.com/)
and writes them to deals.json.

If the fetch fails or returns no deals, the existing deals.json is kept intact.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_FILE = ROOT / "deals.json"

FEED_URL = "https://uk.kindofbook.com/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-GB,en;q=0.9",
}


def parse_price(text: str) -> float | None:
    if "free" in text.lower():
        return 0.0
    match = re.search(r"£\s*(\d+(?:\.\d{1,2})?)", text)
    return float(match.group(1)) if match else None


def fetch_deals() -> list[dict[str, Any]]:
    resp = requests.get(FEED_URL, headers=HEADERS, timeout=20)
    print(f"Status: {resp.status_code}, HTML length: {len(resp.text)}")
    soup = BeautifulSoup(resp.text, "html.parser")
    print("Title:", soup.title.get_text(strip=True) if soup.title else "None")

    links = soup.find_all("a", href=True)
    print(f"Total links found: {len(links)}")
    for a in links[:20]:
        print("LINK:", repr(a.get_text(" ", strip=True)[:60]), "->", a["href"][:80])

    return []

def main() -> None:
    try:
        deals = fetch_deals()
    except Exception as exc:
        print(f"Fetch failed ({exc}); keeping existing {OUTPUT_FILE.name}.")
        return

    if not deals:
        print(f"No 99p deals parsed; keeping existing {OUTPUT_FILE.name}.")
        return

    payload = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "deals": deals,
    }
    OUTPUT_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(deals)} deals to {OUTPUT_FILE.name}.")


if __name__ == "__main__":
    main()
