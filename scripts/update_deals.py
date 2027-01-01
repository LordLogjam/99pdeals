"""
Fetches UK 99p Kindle Deals and writes them to deals.json.

Note: Amazon actively rate-limits and uses CAPTCHAs on direct scraping.
If a fetch is blocked or returns no deals, this script keeps the existing
deals.json intact so your GitHub Pages site never goes blank.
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

DEALS_URL = "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-GB,en;q=0.9",
}


def parse_price(text: str) -> float | None:
    match = re.search(r"£\s*(\d+(?:\.\d{1,2})?)", text)
    return float(match.group(1)) if match else None


def parse_rating(text: str) -> float:
    match = re.search(r"(\d+(?:\.\d+)?)\s+out of\s+5", text)
    return float(match.group(1)) if match else 0.0


def parse_reviews(text: str) -> int:
    digits = re.sub(r"[^\d]", "", text)
    return int(digits) if digits else 0


def fetch_deals() -> list[dict[str, Any]]:
    resp = requests.get(DEALS_URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    print(f"Status: {resp.status_code}, HTML length: {len(resp.text)}, Cards found: {len(soup.select('div[data-asin], div.s-result-item'))}")
    if "captcha" in resp.text.lower() or "validatecaptcha" in resp.text.lower():
        print("Amazon returned a CAPTCHA page; skipping update.")
        return []

    results: list[dict[str, Any]] = []
    seen_titles: set[str] = set()

    for card in soup.select("div[data-asin], div.s-result-item"):
        title_el = card.select_one("h2 span, .a-text-normal")
        if not title_el:
            continue
        title = title_el.get_text(strip=True)
        if not title or title.lower() in seen_titles:
            continue

        price_el = card.select_one(".a-price .a-offscreen")
        price = parse_price(price_el.get_text(strip=True)) if price_el else None
        if price is None or price > 0.99:
            continue

        author_el = card.select_one(".a-row .a-size-base+ .a-size-base, .a-color-secondary .a-link-normal")
        author = author_el.get_text(strip=True) if author_el else "Unknown Author"

        rating_el = card.select_one("i.a-icon-star-small span, span.a-icon-alt")
        rating = parse_rating(rating_el.get_text(strip=True)) if rating_el else 0.0

        reviews_el = card.select_one("span.a-size-base.s-underline-text")
        reviews = parse_reviews(reviews_el.get_text(strip=True)) if reviews_el else 0

        link_el = card.select_one("h2 a, a.a-link-normal")
        href = link_el.get("href", "") if link_el else ""
        url = href if href.startswith("http") else f"https://www.amazon.co.uk{href}" if href else DEALS_URL

        seen_titles.add(title.lower())
        results.append(
            {
                "title": title,
                "author": author,
                "genre": "Kindle Deal",
                "price": price,
                "rating": rating,
                "reviews": reviews,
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
