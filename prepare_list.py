#!/usr/bin/env python3
"""Generate a list of URLs for crawling (same-language pages).

Default source: Wikipedia random pages for a given language edition.
This satisfies the requirement that the list can be found on the internet.
"""

from __future__ import annotations

import argparse
import sys
import time
from typing import List
from urllib.parse import quote

import requests


def fetch_random_titles(lang: str, count: int, delay: float, timeout: float, retries: int) -> List[str]:
    titles: List[str] = []
    remaining = count
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "oip-crawler/1.0 (+https://example.com; educational)"
        }
    )

    # MediaWiki API allows up to 500 random pages per request for bots.
    # We chunk to stay within limits.
    while remaining > 0:
        batch = min(remaining, 500)
        url = (
            f"https://{lang}.wikipedia.org/w/api.php"
            f"?action=query&format=json&list=random&rnnamespace=0&rnlimit={batch}"
        )
        last_exc: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                resp = session.get(url, timeout=timeout)
                resp.raise_for_status()
                last_exc = None
                break
            except Exception as exc:
                last_exc = exc
                if attempt < retries:
                    time.sleep(1.0)
        if last_exc is not None:
            raise RuntimeError(f"Failed to fetch random pages: {last_exc}") from last_exc

        data = resp.json()
        random_items = data.get("query", {}).get("random", [])
        for item in random_items:
            title = item.get("title")
            if title:
                titles.append(title)
        remaining = count - len(titles)
        if remaining > 0 and delay > 0:
            time.sleep(delay)

    return titles[:count]


def titles_to_urls(lang: str, titles: List[str]) -> List[str]:
    urls: List[str] = []
    for title in titles:
        # Wikipedia titles use spaces; convert to underscores and URL-encode.
        safe_title = quote(title.replace(" ", "_"))
        urls.append(f"https://{lang}.wikipedia.org/wiki/{safe_title}")
    return urls


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare a list of URLs to crawl")
    parser.add_argument("--count", type=int, default=120, help="How many URLs to generate")
    parser.add_argument("--lang", type=str, default="ru", help="Wikipedia language code")
    parser.add_argument("--output", type=str, default="urls.txt", help="Output file")
    parser.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="Delay between API requests (seconds)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="Request timeout (seconds)",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        help="Retry failed API requests this many times",
    )

    args = parser.parse_args()

    if args.count <= 0:
        print("--count must be positive", file=sys.stderr)
        return 2

    try:
        titles = fetch_random_titles(args.lang, args.count, args.delay, args.timeout, args.retries)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    urls = titles_to_urls(args.lang, titles)

    with open(args.output, "w", encoding="utf-8") as f:
        for url in urls:
            f.write(url + "\n")

    print(f"Wrote {len(urls)} URLs to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
