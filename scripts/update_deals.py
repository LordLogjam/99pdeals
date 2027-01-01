"""
Fetches daily UK £0.99 Kindle deals from multiple aggregators:
- KindofBook UK (homepage + /deals)
- Kindle Daily Deal UK (kindledailydeal.co.uk)

Enriches any "Kindle Deal" placeholder genre using the free Open Library API,
merges and deduplicates by ASIN, then writes them to deals.json.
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

FEED_URLS = [
    ("KindofBook UK (home)", "https://uk.kindofbook.com/"),
    ("KindofBook UK (/deals)", "https://uk.kindofbook.com/deals"),
    ("Kindle Daily Deal UK", "https://kindledailydeal.co.uk/"),
    ("eReaderIQ UK", "https://uk.ereaderiq.com/"),
]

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
    lower = text.lower()
    for candidate in KNOWN_GENRES:
        if candidate.lower() in lower:
            return candidate
    return "Kindle Deal"


def map_categories_to_genre(raw_text: str) -> str:
    lower = raw_text.lower()
    mapping = [
        (["science fiction", "sci-fi", "cyberpunk", "space opera"], "Sci-Fi"),
        (["fantasy", "epic fantasy", "urban fantasy", "magic"], "Fantasy"),
        (["thriller", "suspense", "espionage"], "Thriller"),
        (["mystery", "detective", "crime"], "Crime"),
        (["historical fiction", "history"], "Historical Fiction"),
        (["horror", "gothic", "ghost"], "Horror"),
        (["romance", "love stories"], "Romance"),
        (["humor", "humour", "comedy"], "Humour"),
        (["biography", "memoir", "autobiography"], "Biography"),
        (["nonfiction", "non-fiction", "self-help", "business"], "Non-Fiction"),
        (["fiction"], "General Fiction"),
    ]
    for keywords, label in mapping:
        if any(kw in lower for kw in keywords):
            return label
    return "Kindle Deal"


def lookup_genre_openlibrary(title: str, author: str) -> str:
    """Fallback lookup using Google Books first, then Open Library."""
    primary_author = author.split(",")[0].strip() if author and author != "Unknown Author" else ""
    plain_query = f"{title} {primary_author}".strip()

    # 1. Try Google Books API with broader query
    try:
        resp = requests.get(
            "https://www.googleapis.com/books/v1/volumes",
            params={"q": plain_query, "maxResults": 1},
            headers=HEADERS,
            timeout=8,
        )
        if resp.status_code != 200:
            print(f"  [Genre] Google Books HTTP {resp.status_code} for '{title}'")
        else:
            items = resp.json().get("items") or []
            if items:
                categories = items[0].get("volumeInfo", {}).get("categories", [])
                if categories:
                    genre = map_categories_to_genre(" | ".join(categories))
                    if genre != "Kindle Deal":
                        print(f"  [Genre] Google Books '{title}' -> {genre} ({categories})")
                        return genre
    except Exception as exc:
        print(f"  [Genre] Google Books error for '{title}': {exc}")

    # 2. Fallback to Open Library with broader query
    try:
        resp = requests.get(
            "https://openlibrary.org/search.json",
            params={"q": plain_query, "limit": 1},
            headers=HEADERS,
            timeout=8,
        )
        if resp.status_code != 200:
            print(f"  [Genre] Open Library HTTP {resp.status_code} for '{title}'")
        else:
            docs = resp.json().get("docs") or []
            if docs:
                subjects = " | ".join(docs[0].get("subject", [])[:25])
                if subjects:
                    genre = map_categories_to_genre(subjects)
                    if genre != "Kindle Deal":
                        print(f"  [Genre] Open Library '{title}' -> {genre}")
                        return genre
    except Exception as exc:
        print(f"  [Genre] Open Library error for '{title}': {exc}")

    print(f"  [Genre] No match for '{title}' by '{author}'")
    return "Kindle Deal"

def extract_title_and_author(link_el, full_text: str) -> tuple[str, str]:
    title_el = link_el.find(["h1", "h2", "h3", "h4"])
    if title_el:
        title = title_el.get_text(" ", strip=True)
    else:
        cleaned = re.sub(r"^-\s*\d+\s*%\s*", "", full_text)
        cleaned = re.sub(r"Bestseller\s*[·•]?\s*", "", cleaned, flags=re.IGNORECASE)
        for _ in range(2):
            for g in KNOWN_GENRES:
                cleaned = re.sub(
                    rf"^{re.escape(g)}\s*[·•]?\s*", "", cleaned, flags=re.IGNORECASE
                )

        if " by " in cleaned:
            title = cleaned.split(" by ", 1)[0].strip(" ·•|-")
        else:
            title = cleaned[:80].strip()

    author_match = re.search(r"\bby\s+([^|•·\n]+)", full_text, flags=re.IGNORECASE)
    author = author_match.group(1).strip() if author_match else "Unknown Author"
    author = re.split(r"\s{2,}|\.\s+[A-Z]|£|Â|\xa0", author)[0].strip()
    # Also remove any stray non-ASCII junk at the very end
    author = re.sub(r"[\sÂ\xa0·•|,-]+$", "", author).strip()

    return title, author


def parse_amazon_links(html: str, seen_asins: set[str]) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    results: list[dict[str, Any]] = []

    for link_el in soup.find_all("a", href=True):
        href = link_el["href"]
        asin_match = re.search(r"amazon\.co\.uk/(?:dp|gp/product)/([A-Z0-9]{10})", href)
        if not asin_match:
            continue

        asin = asin_match.group(1)
        if asin in seen_asins:
            continue

        full_text = link_el.get_text(" ", strip=True)
        parent_text = link_el.parent.get_text(" ", strip=True) if link_el.parent else ""
        price = parse_price(full_text)
        if price is None and parent_text:
            price = parse_price(parent_text)
            if not full_text:
                full_text = parent_text

        if price is None or price > 0.99:
            continue

        title, author = extract_title_and_author(link_el, full_text)
        if not title:
            continue

        genre = extract_genre(f"{full_text} {parent_text}")
        if genre == "Kindle Deal":
            genre = lookup_genre_openlibrary(title, author)

        seen_asins.add(asin)
        results.append(
            {
                "title": title,
                "author": author,
                "genre": genre,
                "price": price,
                "rating": 0.0,
                "reviews": 0,
                "url": f"https://www.amazon.co.uk/dp/{asin}",
            }
        )

    return results


def fetch_deals() -> list[dict[str, Any]]:
    all_deals: list[dict[str, Any]] = []
    seen_asins: set[str] = set()

    for label, url in FEED_URLS:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            resp.raise_for_status()
            resp.encoding = "utf-8"
            found = parse_amazon_links(resp.text, seen_asins)
            print(f"{label}: added {len(found)} new deals (status {resp.status_code}).")
            all_deals.extend(found)
        except Exception as exc:
            print(f"{label}: failed ({exc}); continuing with remaining feeds.")

    return all_deals


def main() -> None:
    deals = fetch_deals()

    if not deals:
        print(f"No 99p deals parsed; keeping existing {OUTPUT_FILE.name}.")
        return

    payload = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "deals": deals,
    }
    OUTPUT_FILE.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {len(deals)} total unique deals to {OUTPUT_FILE.name}.")


if __name__ == "__main__":
    main()
