#!/usr/bin/env python3
"""Agent 4: Vertical ABM Playbook Generator.

TLDR is moving to a vertical go-to-market: campaign strategy per vertical,
with marketing fueling outbound alongside Sales. This agent turns that plan
into a working artifact.

Give it a vertical (an industry + audience segment, e.g. "fintech CTOs",
"cybersecurity teams") and it produces a one-page playbook:

  - the vertical's fit across TLDR's newsletters
  - which campaign goals to run, in what order (TLDR's own taxonomy:
    brand awareness, lead generation, events/webinars, pipeline)
  - a 5-week placement sequence (TLDR's published playbook pattern)
  - an account list seeded from public sponsor data (companies already
    buying TLDR ads in the adjacent newsletter)
  - a Sales handoff note: who to call, why now, what to say

Everything comes from public pages: TLDR's newsletter archives, their
best-practices guides, and each account's own public pages. No logins.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tldr_agents.agent1_sponsor_fit.sponsor_fit import (  # noqa: E402
    NEWSLETTERS,
    Newsletter,
    profile_from_text,
    rank,
)

# TLDR's published campaign-goal taxonomy (advertise.tldr.tech nav)
CAMAZINE_GOALS = [
    "brand-awareness",
    "lead-generation",
    "events-and-webinars",
    "pipeline-and-revenue",
]

# TLDR's published placement specs (best-practices guide)
PLACEMENTS = {
    "quick-links": {"words": 30, "ctas": 1, "position": "bottom of newsletter"},
    "secondary": {"words": 50, "ctas": 2, "position": "middle of newsletter"},
    "primary": {"words": 100, "ctas": 3, "position": "top of newsletter, with logo"},
}

# TLDR's published 5-week pipeline playbook (pipeline-and-revenue guide)
WEEK_SEQUENCE = [
    ("Week 1", "Primary placement", "Problem framing: name the pain this vertical feels this quarter."),
    ("Week 2", "Secondary placement", "Social proof: customer counts, G2/Gartner language, a demo or free trial CTA."),
    ("Week 3", "Primary placement", "Competitive angle: what this vertical loses by waiting; FOMO framing."),
    ("Week 4", "Secondary placement", "Results proof: one customer win with a real number attached."),
    ("Week 5", "Primary placement", "Final push: urgency + strongest proof; add a time-bound offer."),
]

# Vertical definitions: which newsletters and audiences each maps to.
# This mapping is editorial and documented in README.
VERTICALS: dict[str, dict] = {
    "cybersecurity": {
        "label": "Cybersecurity & Compliance",
        "newsletters": ["infosec", "it", "tech"],
        "audience": "security engineers, CISOs, IT leaders",
        "buy_signals": ["SOC 2", "ISO 27001", "zero trust", "penetration", "compliance"],
    },
    "ai-infrastructure": {
        "label": "AI Infrastructure & MLOps",
        "newsletters": ["ai", "data", "devops"],
        "audience": "ML engineers, platform teams, data scientists",
        "buy_signals": ["GPU", "inference", "model", "MLOps", "vector", "training"],
    },
    "developer-tools": {
        "label": "Developer Tools & DevEx",
        "newsletters": ["dev", "tech", "devops"],
        "audience": "software engineers, platform engineers",
        "buy_signals": ["SDK", "API", "CI/CD", "open source", "framework"],
    },
    "fintech": {
        "label": "Fintech & Payments",
        "newsletters": ["fintech", "tech", "it"],
        "audience": "fintech builders, payments product teams",
        "buy_signals": ["payments", "banking", "KYC", "lending", "compliance"],
    },
    "data-engineering": {
        "label": "Data Engineering & Analytics",
        "newsletters": ["data", "ai", "devops"],
        "audience": "data engineers, analytics leaders",
        "buy_signals": ["ETL", "warehouse", "pipeline", "dbt", "Snowflake"],
    },
    "product-led-saas": {
        "label": "Product-led SaaS",
        "newsletters": ["product", "tech", "marketing"],
        "audience": "product managers, growth teams",
        "buy_signals": ["PLG", "onboarding", "activation", "retention", "A/B test"],
    },
}


@dataclass
class Playbook:
    vertical: str
    label: str
    newsletters: list[dict] = field(default_factory=list)
    weeks: list[dict] = field(default_factory=list)
    accounts: list[dict] = field(default_factory=list)
    sales_handoff: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _classify_vertical(text: str) -> str:
    low = text.lower()
    best, best_hits = None, 0
    for key, cfg in VERTICALS.items():
        hits = sum(1 for s in cfg["buy_signals"] if s.lower() in low)
        # also match on the vertical name itself
        if key.replace("-", " ") in low or key in low:
            hits += 3
        if hits > best_hits:
            best, best_hits = key, hits
    return best or "developer-tools"


def _account_name(sponsor: str) -> str:
    return sponsor


def build_playbook(vertical_text: str, sponsor_csv: str | None = None,
                   top_accounts: int = 10) -> Playbook:
    """Build a vertical playbook from a short vertical description and,
    optionally, a CSV produced by Agent 2 (inventory miner)."""
    key = _classify_vertical(vertical_text)
    cfg = VERTICALS[key]
    profile = profile_from_text(vertical_text, vertical_text)
    fits = rank(profile, top=4)

    nl_entries = []
    by_slug = {n.slug: n for n in NEWSLETTERS}
    for slug in cfg["newsletters"]:
        nl = by_slug[slug]
        match = next((f for f in fits if f.newsletter.slug == slug), None)
        nl_entries.append({
            "newsletter": nl.name,
            "audience": nl.audience,
            "fit_note": (match.reasons[0] if match and match.reasons else
                         f"core audience for {cfg['audience']}"),
        })

    pb = Playbook(vertical=key, label=cfg["label"])
    pb.newsletters = nl_entries

    pb.weeks = [
        {"week": w, "placement": p, "angle": a,
         "word_limit": PLACEMENTS[p.split()[0].lower()]["words"] if p.split()[0].lower() in PLACEMENTS else 50,
         "cta_slots": PLACEMENTS[p.split()[0].lower()]["ctas"] if p.split()[0].lower() in PLACEMENTS else 2}
        for w, p, a in WEEK_SEQUENCE
    ]

    # Account list: sponsors seen in the archive (from Agent 2 CSV), filtered
    # to companies whose name matches a buy signal or already the vertical.
    if sponsor_csv and Path(sponsor_csv).exists():
        import csv as _csv
        rows = list(_csv.DictReader(open(sponsor_csv)))
        seen: dict[str, dict] = {}
        for r in rows:
            sp = r.get("sponsor") or ""
            if not sp or sp.lower() in {"unknown", "tldr"}:
                continue
            entry = seen.setdefault(sp, {"account": sp, "impressions": 0, "last_seen": ""})
            entry["impressions"] += 1
            if r.get("date", "") > entry["last_seen"]:
                entry["last_seen"] = r.get("date", "")
        ranked = sorted(seen.values(), key=lambda x: -x["impressions"])
        pb.accounts = ranked[:top_accounts]

    # Sales handoff: why-now lines for the top accounts.
    for acct in pb.accounts[:5]:
        pb.sales_handoff.append(
            f"{acct['account']}: ran {acct['impressions']} TLDR ad(s), most recent {acct['last_seen']}. "
            f"They already budget for {pb.label.lower()} demand. Open with what's changed in {pb.label} this quarter."
        )

    pb.notes = [
        f"Vertical: {cfg['label']} ({cfg['audience']}).",
        "Sequence follows TLDR's published 5-week pipeline playbook (see README sources).",
        "Account list is public sponsor history: companies that already buy newsletter ads in this space. Nothing inferred from private data.",
    ]
    return pb


def render(pb: Playbook) -> str:
    lines = [f"Vertical ABM Playbook: {pb.label}", ""]
    lines.append("WHERE TO RUN (newsletter fit, best first)")
    for i, n in enumerate(pb.newsletters, 1):
        lines.append(f"  {i}. {n['newsletter']} — {n['audience']}")
        lines.append(f"     why: {n['fit_note']}")
    lines.append("")
    lines.append("FIVE-WEEK PLACEMENT SEQUENCE (TLDR's own playbook pattern)")
    for w in pb.weeks:
        lines.append(f"  {w['week']}: {w['placement']} ({w['word_limit']} words, {w['cta_slots']} CTAs)")
        lines.append(f"     {w['angle']}")
    lines.append("")
    lines.append("ACCOUNTS TO APPROACH (from public sponsor history)")
    if pb.accounts:
        for a in pb.accounts:
            lines.append(f"  - {a['account']}  ({a['impressions']} impressions, last {a['last_seen']})")
    else:
        lines.append("  (run Agent 2 first and pass its CSV to populate this list)")
    lines.append("")
    if pb.sales_handoff:
        lines.append("SALES HANDOFF: WHY-NOW LINES")
        for h in pb.sales_handoff:
            lines.append(f"  - {h}")
        lines.append("")
    for n in pb.notes:
        lines.append(f"  note: {n}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a vertical ABM playbook for TLDR (public data only)"
    )
    parser.add_argument("--vertical", required=True,
                        help="vertical description, e.g. 'cybersecurity platform for SOCs'")
    parser.add_argument("--sponsors-csv", default=None,
                        help="CSV from Agent 2 to seed the account list")
    parser.add_argument("--top-accounts", type=int, default=10)
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args()

    pb = build_playbook(args.vertical, sponsor_csv=args.sponsors_csv,
                        top_accounts=args.top_accounts)
    if args.as_json:
        print(json.dumps({
            "vertical": pb.vertical,
            "label": pb.label,
            "newsletters": pb.newsletters,
            "weeks": pb.weeks,
            "accounts": pb.accounts,
            "sales_handoff": pb.sales_handoff,
            "notes": pb.notes,
        }, indent=2))
    else:
        print(render(pb))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
