#!/usr/bin/env python3
"""Simple crawler that downloads HTML pages from a prepared URL list.

- Saves raw HTML (no cleaning)
- Ensures content-type is HTML
- Writes index.txt with file number and URL
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import List, Tuple

import requests

HTML_CONTENT_TYPES = ("text/html", "application/xhtml+xml")


def is_html_content(content_type: str | None) -> bool:
    if not content_type:
        return False
    return any(ct in content_type.lower() for ct in HTML_CONTENT_TYPES)


def read_urls(path: Path) -> List[str]:
    urls: List[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        urls.append(line)
    return urls


def fetch_url(session: requests.Session, url: str, timeout: float) -> Tuple[bool, bytes, str]:
    try:
        resp = session.get(url, timeout=timeout, allow_redirects=True)
        if resp.status_code != 200:
            return False, b"", f"HTTP {resp.status_code}"
        if not is_html_content(resp.headers.get("Content-Type")):
            return False, b"", "Non-HTML content"
        content = resp.content
        if len(content) < 500:
            return False, b"", "Content too small"
        return True, content, ""
    except requests.RequestException as exc:
        return False, b"", f"Request error: {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Download HTML pages from a URL list")
    parser.add_argument("--input", type=str, default="urls.txt", help="Input URL list")
    parser.add_argument("--output-dir", type=str, default="dump", help="Where to save pages")
    parser.add_argument("--index", type=str, default="index.txt", help="Index output file")
    parser.add_argument(
        "--max-pages",
        type=int,
        default=0,
        help="Stop after saving this many pages (0 = no limit)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.0,
        help="Delay between requests (seconds)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=20.0,
        help="Request timeout (seconds)",
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 2

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    urls = read_urls(input_path)
    if not urls:
        print("No URLs found in input file", file=sys.stderr)
        return 2

    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "oip-crawler/1.0 (+https://example.com; educational)"
        }
    )

    index_lines: List[str] = []
    report_lines: List[str] = []
    saved = 0

    for idx, url in enumerate(urls, start=1):
        if args.max_pages and saved >= args.max_pages:
            break

        ok, content, error = fetch_url(session, url, timeout=args.timeout)
        if not ok:
            report_lines.append(f"{url}\t{error}")
            continue

        saved += 1
        filename = f"{saved:04d}.txt"
        file_path = output_dir / filename
        try:
            with open(file_path, "wb") as f:
                f.write(content)
        except OSError as exc:
            report_lines.append(f"{url}\tWrite error: {exc}")
            saved -= 1
            continue

        index_lines.append(f"{saved:04d}\t{url}")

        if args.delay > 0:
            time.sleep(args.delay)

    # Write index file
    Path(args.index).write_text("\n".join(index_lines) + ("\n" if index_lines else ""), encoding="utf-8")

    # Optional report for skipped URLs
    if report_lines:
        Path("report.txt").write_text(
            "\n".join(report_lines) + "\n",
            encoding="utf-8",
        )

    print(f"Saved {saved} page(s) to {output_dir}")
    if report_lines:
        print(f"Skipped {len(report_lines)} URL(s); see report.txt")

    if args.max_pages and saved < args.max_pages:
        print(
            f"Warning: only {saved} pages saved; "
            f"increase list size or loosen filters",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
