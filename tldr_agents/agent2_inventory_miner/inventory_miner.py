#!/usr/bin/env python3
"""Agent 2: Inventory & Cadence Miner.

Crawl TLDR's public issue archives for a newsletter and produce a repeatable
view of who is buying what: every sponsor seen, which dates and slots they
occupied, frequency, and recency. Output is CSV/JSON a demand-gen person can
pivot without learning anything new.

Usage:
    python agent2_inventory_miner/inventory_miner.py --newsletter tech \\
        --start 2026-11-03 --end 2026-12-05 --out outputs/tech.csv

Only issues that return HTTP 200 with HTML are parsed; skip days are noted.
"""

from __future__ import annotations

import argparse
import collections
import csv
import html
import json
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tldr_agents.common.fetch import fetch_issue  # noqa: E402
from tldr_agents.common.tldr_page import (  # noqa: E402
    Ad,
    LegacyAd,
    detect_template,
    parse_kf_ads,
    parse_legacy_ads,
)

CACHE_DIR = Path(__file__).resolve().parents[2] / "cache" / "pages"

# Reverse the common utm_source/utm_campaign tracking slugs to a vendor name
# where the source slug is the obvious vendor brand. Anything unresolved
# stays as the raw campaign slug: never guess a brand.
_CAMPAIGN_BRAND_HINTS = {
    "delinea": "Delinea",
    "qawolf": "QA Wolf",
    "meticulous": "Meticulous",
    "marqeta": "Marqeta",
}

_DOMAIN_BRAND_HINTS = {
    "aws.amazon.com": "AWS",
    "amazon.com": "AWS",
    "cloud.google.com": "Google Cloud",
    "azure.microsoft.com": "Microsoft Azure",
    "microsoft.com": "Microsoft",
    "anthropic.com": "Anthropic",
    "openai.com": "OpenAI",
    "github.com": "GitHub",
    "gitlab.com": "GitLab",
    "slack.com": "Slack",
    "notion.so": "Notion",
    "notion.com": "Notion",
    "atlassian.com": "Atlassian",
    "delinea.com": "Delinea",
    "qawolf.com": "QA Wolf",
    "meticulous.ai": "Meticulous",
    "marqeta.com": "Marqeta",
    "cockroachlabs.com": "Cockroach Labs",
    "mongodb.com": "MongoDB",
    "datadoghq.com": "Datadog",
    "grafana.com": "Grafana",
    "sentry.io": "Sentry",
    "sourcegraph.com": "Sourcegraph",
    "warp.dev": "Warp",
    "cursor.com": "Cursor",
    "linear.app": "Linear",
    "vercel.com": "Vercel",
    "netlify.com": "Netlify",
    "supabase.com": "Supabase",
    "planetscale.com": "PlanetScale",
    "neon.tech": "Neon",
    "temporal.io": "Temporal",
    "dbt-labs.com": "dbt Labs",
    "snowflake.com": "Snowflake",
    "databricks.com": "Databricks",
    "confluent.io": "Confluent",
    "stripe.com": "Stripe",
    "plaid.com": "Plaid",
    "melio.com": "Melio",
    "ramp.com": "Ramp",
    "brex.com": "Brex",
}


def _campaign_vendor(campaign: str | None) -> str | None:
    if not campaign:
        return None
    low = campaign.lower()
    for frag, brand in _CAMPAIGN_BRAND_HINTS.items():
        if frag in low:
            return brand
    return None


def _domain_vendor(url: str | None) -> str | None:
    if not url:
        return None
    m = re.match(r"https?://([^/\"?]+)", html.unescape(url))
    if not m:
        return None
    domain = m.group(1).removeprefix("www.").lower()
    if domain in _DOMAIN_BRAND_HINTS:
        return _DOMAIN_BRAND_HINTS[domain]
    base = domain.split(".")[-2] if domain.count(".") >= 1 else domain
    return base.capitalize() if base else None


def daterange(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def is_weekday(d: date) -> bool:
    return d.weekday() < 5


def parse_issue(path: Path, newsletter: str, day: date) -> list[dict]:
    page = path.read_text(errors="replace")
    template = detect_template(page)
    rows: list[dict] = []
    if template == "modern":
        for ad in parse_kf_ads(page):
            rows.append(_row(newsletter, day, template, ad.sponsor, ad.headline,
                             ad.slot, ad.url))
    elif template == "legacy":
        for item in parse_legacy_ads(page):
            vendor = _campaign_vendor(item.campaign) or _domain_vendor(item.url) or "unknown"
            rows.append(_row(newsletter, day, template, vendor, item.headline,
                             item.slot, item.url))
    return rows


def _row(newsletter, day, template, sponsor, headline, slot, url) -> dict:
    return {
        "date": day.isoformat(),
        "weekday": day.strftime("%a"),
        "newsletter": newsletter,
        "template": template,
        "sponsor": sponsor,
        "slot": slot or "unspecified",
        "headline": headline,
        "url": url or "",
    }


def collect(newsletter: str, start: date, end: date, sleep: float = 0.4) -> tuple[list[dict], list[str]]:
    rows: list[dict] = []
    skipped: list[str] = []
    for day in daterange(start, end):
        if not is_weekday(day):
            continue  # TLDR's daily archives run on weekdays
        dest = CACHE_DIR / f"issue_{newsletter}_{day.isoformat()}.html"
        try:
            if not dest.exists():
                fetch_issue(newsletter, day.isoformat(), dest)
            rows.extend(parse_issue(dest, newsletter, day))
        except Exception as err:  # noqa: BLE001
            skipped.append(f"{day.isoformat()}: {err}")
        time.sleep(sleep)
    return rows, skipped


def summarise(rows: list[dict]) -> str:
    by_sponsor = collections.Counter(r["sponsor"] for r in rows)
    by_slot = collections.Counter(r["slot"] for r in rows)
    lines = [
        f"Issues parsed: {len(set(r['date'] for r in rows))}, ad impressions: {len(rows)}",
        "",
        "Sponsor share (share of ad slots seen):",
    ]
    total = sum(by_sponsor.values()) or 1
    for sponsor, count in by_sponsor.most_common(15):
        pct = 100.0 * count / total
        lines.append(f"  {sponsor:<38} {count:>3}  ({pct:.0f}%)")
    lines.append("")
    lines.append("Slot mix:")
    for slot, count in by_slot.most_common(10):
        lines.append(f"  {slot:<60} {count:>3}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Mine TLDR archives for sponsor inventory")
    parser.add_argument("--newsletter", required=True)
    parser.add_argument("--start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="YYYY-MM-DD")
    parser.add_argument("--out", default=None, help="output CSV path (default outputs/<nl>.csv)")
    parser.add_argument("--json-out", default=None, help="optional JSON path")
    parser.add_argument("--sleep", type=float, default=0.4, help="seconds between requests")
    parser.add_argument("--summary", action="store_true", help="print share summary")
    args = parser.parse_args()

    start = datetime.strptime(args.start, "%Y-%m-%d").date()
    end = datetime.strptime(args.end, "%Y-%m-%d").date()
    rows, skipped = collect(args.newsletter, start, end, sleep=args.sleep)

    out = Path(args.out or f"outputs/{args.newsletter}.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    if rows:
        with out.open("w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(rows, indent=2))

    if skipped:
        print(f"skipped days ({len(skipped)}): {skipped[:5]}{'...' if len(skipped) > 5 else ''}",
              file=sys.stderr)
    print(f"wrote {len(rows)} ad rows to {out}")
    if args.summary:
        print()
        print(summarise(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
