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
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    results: list[dict[str, Any]] = []
    seen_titles: set[str] = set()

    # Walk each deal link ("View deal") and climb to its enclosing card container
    for link_el in soup.find_all("a", href=True):
        link_text = link_el.get_text(" ", strip=True)
        if "view deal" not in link_text.lower():
            continue

        card = link_el.find_parent(["article", "li", "section"]) or link_el.parent.parent
        if not card:
            continue

        full_text = card.get_text(" | ", strip=True)
        price = parse_price(full_text)
        if price is None or price > 0.99:
            continue

        # Extract title from heading tag if present
        title_el = card.find(["h1", "h2", "h3", "h4"])
        title = title_el.get_text(" ", strip=True) if title_el else ""
        if not title or title.lower() in seen_titles:
            continue

        # Extract author ("by Author Name")
        author_match = re.search(r"\bby\s+([^|•·\n]+)", full_text, flags=re.IGNORECASE)
        author = author_match.group(1).strip() if author_match else "Unknown Author"

        # Extract a simple genre label from common tags
        genre = "Kindle Deal"
        for candidate in [
            "Sci-Fi", "Science Fiction", "Fantasy", "Thriller & Mystery",
            "Thriller", "Crime", "Mystery", "Historical Fiction",
            "Literary Fiction", "Romance", "Horror", "Non-Fiction",
            "Action & Adventure", "Humour", "Biography",
        ]:
            if candidate.lower() in full_text.lower():
                genre = candidate
                break

        href = link_el["href"]
        url = href if href.startswith("http") else f"https://uk.kindofbook.com{href}"

        seen_titles.add(title.lower())
        results.append(
            {
                "title": title,
                "author": author,
                "genre": genre,
                "price": price,
                "rating": 0.0,
                "reviews": 0,
                "url": url,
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
