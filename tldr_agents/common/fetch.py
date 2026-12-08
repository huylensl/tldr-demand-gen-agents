#!/usr/bin/env python3
"""Fetch a TLDR page (issue or homepage) and cache it locally.

Page structure, verified 2026-12:

- ``tldr.tech`` homepage: renders the CURRENT issue with the modern
  ``kf-ad`` template (ads carry ``data-placement-slot`` and there is an
  embedded ``"placement":{...}`` JSON blob).
- ``tldr.tech/{newsletter}/{date}``: archive issue pages use the legacy
  template (ad headlines marked ``<h3>... (Sponsor)</h3>``, links carry
  sponsor tracking params).
- Weekend dates have no issue and 308/307-redirect to the homepage; we
  treat redirects as MissingIssue rather than silently parsing the
  homepage as if it were an issue.

No API keys. Plain HTTP GETs to pages the site publishes for browsing
(robots.txt allows).
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time
import urllib.request

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"
)
BASE = "https://tldr.tech/{newsletter}/{date}"
HOME = "https://tldr.tech"
CACHE_DIR = pathlib.Path(__file__).resolve().parent.parent / "cache" / "pages"


class MissingIssue(RuntimeError):
    """The requested newsletter/date has no issue page (or redirects)."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102
        return None

    def http_error_302(self, req, fp, code, msg, headers):  # noqa: D102
        raise MissingIssue(f"redirected ({code}): issue likely does not exist")

    http_error_301 = http_error_302
    http_error_303 = http_error_302
    http_error_307 = http_error_302
    http_error_308 = http_error_302


def fetch_issue(newsletter: str, date: str, dest: pathlib.Path, retries: int = 3) -> pathlib.Path:
    """Fetch an archive issue page. Raises MissingIssue for weekend dates."""
    url = BASE.format(newsletter=newsletter, date=date)
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            opener = urllib.request.build_opener(_NoRedirect())
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with opener.open(req, timeout=30) as resp:
                if resp.status != 200:
                    raise MissingIssue(f"HTTP {resp.status} for {url}")
                body = resp.read()
            if len(body) < 5_000:
                raise MissingIssue(f"suspiciously small response for {url}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
            return dest
        except MissingIssue:
            raise
        except Exception as err:  # noqa: BLE001 - report and retry
            last_err = err
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Failed to fetch {url}: {last_err}") from last_err


def fetch_homepage(dest: pathlib.Path, retries: int = 3) -> pathlib.Path:
    """Fetch the TLDR homepage (carries the current issue in modern template)."""
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(HOME, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"HTTP {resp.status} for {HOME}")
                body = resp.read()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
            return dest
        except Exception as err:  # noqa: BLE001
            last_err = err
            if attempt < retries:
                time.sleep(2 * attempt)
    raise RuntimeError(f"Failed to fetch {HOME}: {last_err}") from last_err


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch a TLDR page into cache/pages/")
    parser.add_argument("--newsletter", help="issue to fetch, e.g. tech, ai, dev")
    parser.add_argument("--date", help="YYYY-MM-DD (issue only)")
    parser.add_argument("--homepage", action="store_true", help="fetch the homepage instead")
    parser.add_argument("--dest", default=None, help="override cache path")
    args = parser.parse_args()

    if args.homepage:
        dest = pathlib.Path(args.dest) if args.dest else CACHE_DIR / "homepage.html"
        try:
            path = fetch_homepage(dest)
        except RuntimeError as err:
            print(f"ERROR: {err}", file=sys.stderr)
            return 1
    elif args.newsletter and args.date:
        dest = (
            pathlib.Path(args.dest)
            if args.dest
            else CACHE_DIR / f"issue_{args.newsletter}_{args.date}.html"
        )
        try:
            path = fetch_issue(args.newsletter, args.date, dest)
        except MissingIssue as err:
            print(f"NO ISSUE: {err}", file=sys.stderr)
            return 2
        except RuntimeError as err:
            print(f"ERROR: {err}", file=sys.stderr)
            return 1
    else:
        parser.error("provide --homepage, or --newsletter + --date")
        return 2

    print(f"saved {path} ({path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
