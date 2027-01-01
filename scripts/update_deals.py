"""
Fetches daily UK £0.99 Kindle deals from KindofBook UK (https://uk.kindofbook.com/)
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

KNOWN_GENRES = [
    "Thriller & Mystery",
    "Historical Fiction",
    "General Fiction",
    "Literary Fiction",
    "Science Fiction",
    "Sci-Fi",
    "Action & Adventure",
    "Thriller",
    "Mystery",
    "Crime",
    "Fantasy",
    "Romance",
    "Horror",
    "Humour",
    "Nonfiction",
    "Non-Fiction",
    "Biography",
]


def parse_price(text: str) -> float | None:
    if re.search(r"\bfree\b", text, flags=re.IGNORECASE):
        return 0.0
    match = re.search(r"£\s*(\d+(?:\.\d{1,2})?)", text)
    return float(match.group(1)) if match else None


def extract_genre(text: str) -> str:
    for candidate in KNOWN_GENRES:
        if candidate.lower() in text.lower():
            return candidate
    return "Kindle Deal"


def extract_title_and_author(link_el, full_text: str) -> tuple[str, str]:
    # Prefer structured heading tag inside the card if present
    title_el = link_el.find(["h1", "h2", "h3", "h4"])
    if title_el:
        title = title_el.get_text(" ", strip=True)
    else:
        # Strip leading discount/bestseller/genre prefixes, then take text before " by "
        cleaned = re.sub(r"^-\s*\d+\s*%\s*", "", full_text)
        cleaned = re.sub(r"Bestseller\s*[·•]?\s*", "", cleaned, flags=re.IGNORECASE)
        for g in KNOWN_GENRES:
            cleaned = re.sub(rf"^{re.escape(g)}\s*[·•]?\s*", "", cleaned, flags=re.IGNORECASE)
        # Run a second pass in case there were two genres (e.g. "Romance · Humour")
        for g in KNOWN_GENRES:
            cleaned = re.sub(rf"^{re.escape(g)}\s*[·•]?\s*", "", cleaned, flags=re.IGNORECASE)

        if " by " in cleaned:
            title = cleaned.split(" by ", 1)[0].strip(" ·•|-")
        else:
            title = cleaned[:80].strip()

    author_match = re.search(r"\bby\s+([^|•·\n]+)", full_text, flags=re.IGNORECASE)
    author = author_match.group(1).strip() if author_match else "Unknown Author"
    # Trim blurb text if author string captured extra sentences
    author = re.split(r"\s{2,}|\.\s+[A-Z]|£", author)[0].strip()

    return title, author


def fetch_deals() -> list[dict[str, Any]]:
    resp = requests.get(FEED_URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    results: list[dict[str, Any]] = []
    seen_asins: set[str] = set()

    for link_el in soup.find_all("a", href=True):
        href = link_el["href"]
        asin_match = re.search(r"amazon\.co\.uk/dp/([A-Z0-9]{10})", href)
        if not asin_match:
            continue

        asin = asin_match.group(1)
        if asin in seen_asins:
            continue

        full_text = link_el.get_text(" ", strip=True)
        price = parse_price(full_text)
        if price is None:
            # Check parent container in case the price sits just outside the <a> tag
            parent_text = link_el.parent.get_text(" ", strip=True) if link_el.parent else ""
            price = parse_price(parent_text)

        if price is None or price > 0.99:
            continue

        title, author = extract_title_and_author(link_el, full_text)
        if not title:
            continue

        seen_asins.add(asin)
        results.append(
            {
                "title": title,
                "author": author,
                "genre": extract_genre(full_text),
                "price": price,
                "rating": 0.0,
                "reviews": 0,
                "url": f"https://www.amazon.co.uk/dp/{asin}",
            }
        )

    return results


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
