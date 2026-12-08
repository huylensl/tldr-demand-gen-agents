#!/usr/bin/env python3
"""Agent 4: Account-Based Marketing Engine (identify, score, orchestrate).

TLDR's demand-gen motion: grow marketing-sourced pipeline, think in
accounts and verticals, and fuel outbound alongside Sales. This agent is
the working core of that motion:

  1. IDENTIFY   Build the account universe from TLDR's public sponsor
                history (who is already buying newsletter ads) plus
                optional seed accounts.
  2. SCORE      Rank every account on intent (recency + frequency +
                breadth of TLDR ad runs) and fit (vertical match).
  3. TIER       A / B / C by total score.
  4. ORCHESTRATE  Assign each tier a touch plan across the channels the
                JD names: dynamic newsletter ads, email nurture series,
                direct mail, field events, and the sales handoff.

Everything is public-data: no logins, no scraping behind walls. The touch
plan is an assignment humans execute; the tool schedules and justifies,
it doesn't send anything.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tldr_agents.agent1_sponsor_fit.sponsor_fit import (  # noqa: E402
    NEWSLETTERS,
    profile_from_text,
    rank,
)
from tldr_agents.agent4_vertical_abm.verticals import (  # noqa: E402
    known_vendor_score,
    resolve_vertical,
    vertical_fit_keywords,
)

# --- tier thresholds and touch plans -----------------------------------------

TIER_THRESHOLDS = {"A": 70.0, "B": 45.0}  # else C

# TLDR campaign-goal taxonomy from advertise.tldr.tech:
# brand awareness / lead generation / events-webinars / pipeline-revenue
TOUCH_PLANS: dict[str, list[dict]] = {
    "A": [
        {"touch": "Dynamic newsletter ad", "channel": "TLDR Primary placement",
         "timing": "Weeks 1-2",
         "detail": "100 words, 3 CTAs, creative personalized to the vertical (problem framing)."},
        {"touch": "Email nurture 1/3", "channel": "HubSpot lifecycle email",
         "timing": "Week 1",
         "detail": "Subject: the vertical's sharpest pain. Body: one free high-value asset (ungated guide)."},
        {"touch": "Email nurture 2/3", "channel": "HubSpot lifecycle email",
         "timing": "Week 2",
         "detail": "Subject: proof. Body: one customer win with a real number. CTA: demo or trial."},
        {"touch": "Email nurture 3/3", "channel": "HubSpot lifecycle email",
         "timing": "Week 3",
         "detail": "Subject: event invitation. Body: webinar or roundtable for this vertical."},
        {"touch": "Direct mail", "channel": "Gifting (book or personalized item)",
         "timing": "Week 3",
         "detail": "Send after the first nurture open. Reference the newsletter campaign they ran."},
        {"touch": "Field event", "channel": "Webinar / executive dinner invite",
         "timing": "Week 4",
         "detail": "Personal invite naming the speakers. Sales joins the thread."},
        {"touch": "Sales handoff", "channel": "Human (AE/SDR call)",
         "timing": "Week 2 onward",
         "detail": "Why-now line from this tool: what they advertised, when, and what changed."},
    ],
    "B": [
        {"touch": "Dynamic newsletter ad", "channel": "TLDR Secondary placement",
         "timing": "Weeks 1-2",
         "detail": "50 words, 2 CTAs, vertical-personalized creative."},
        {"touch": "Email nurture 1/2", "channel": "HubSpot lifecycle email",
         "timing": "Week 1",
         "detail": "Value asset first. Save the pitch for email 2."},
        {"touch": "Email nurture 2/2", "channel": "HubSpot lifecycle email",
         "timing": "Week 3",
         "detail": "Customer proof + webinar invite combined."},
        {"touch": "Field event", "channel": "Webinar invite",
         "timing": "Week 4",
         "detail": "Generic invite, personalized subject line."},
        {"touch": "Sales handoff", "channel": "Human (SDR touch)",
         "timing": "Week 3",
         "detail": "Why-now line plus which placement to upsize if they engage."},
    ],
    "C": [
        {"touch": "Newsletter quick-links", "channel": "TLDR Quick Links slot",
         "timing": "Any week",
         "detail": "30 words, 1 CTA. Cheapest proof-of-engagement buy."},
        {"touch": "Email nurture (light)", "channel": "HubSpot one-off",
         "timing": "Single send",
         "detail": "One value email. Only continue if clicked or replied."},
        {"touch": "Sales handoff", "channel": "Human (queued, not priority)",
         "timing": "After first engagement signal",
         "detail": "Revisit when they run another TLDR ad or click a nurture."},
    ],
}

FIT_URL_CAP = 10.0  # fit component max points


# --- account data model -------------------------------------------------------

@dataclass
class Account:
    name: str
    domain: str = ""
    newsletters: list[str] = field(default_factory=list)
    impressions: int = 0
    first_seen: str = ""
    last_seen: str = ""
    slots: list[str] = field(default_factory=list)
    recency_score: float = 0.0
    frequency_score: float = 0.0
    breadth_score: float = 0.0
    fit_score: float = 5.0  # neutral until a URL or keyword evidence says otherwise
    fit_reason: str = "no fit evidence: neutral default"
    total: float = 0.0
    tier: str = "C"

    def compute(self) -> None:
        self.total = round(
            self.recency_score + self.frequency_score + self.breadth_score + self.fit_score, 1
        )
        if self.total >= TIER_THRESHOLDS["A"]:
            self.tier = "A"
        elif self.total >= TIER_THRESHOLDS["B"]:
            self.tier = "B"
        else:
            self.tier = "C"


def _days_since(date_str: str) -> int | None:
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return None
    return max(0, (date.today() - d).days)


def _recency_points(last_seen: str) -> float:
    days = _days_since(last_seen)
    if days is None:
        return 0.0
    if days <= 7:
        return 35.0
    if days <= 14:
        return 28.0
    if days <= 30:
        return 20.0
    if days <= 60:
        return 10.0
    return 4.0


def _fit_points_from_name(name: str, keywords: list[str]) -> tuple[float, str]:
    """Score account-name fit against the vertical's keyword list."""
    low = name.lower()
    hits = [k for k in keywords if k.lower() in low]
    if hits:
        return min(10.0, 5.0 + 2.5 * len(hits)), f"name matches {', '.join(hits)}"
    # Domain-style hints: 'sec'/'snyk'/'delinea' style tokens are hard; fall
    # back on well-known security-product name fragments.
    security_frags = ("sec", "guard", "shield", "trust", "cyber", "defen", "sentinel")
    if any(f in low for f in security_frags):
        return 7.5, "name suggests a security product"
    return 5.0, "no fit evidence: neutral default"


def _fit_points_from_url(url: str, vertical: str) -> tuple[float, str]:
    """Fetch the account's page and score it against the vertical's newsletters."""
    try:
        from tldr_agents.agent1_sponsor_fit.sponsor_fit import profile_from_url
        profile = profile_from_url(url)
        fits = rank(profile, top=4)
        target = set(resolve_vertical(vertical)["newsletters"]) if vertical else set()
        best = 0.0
        best_name = ""
        for f in fits:
            weight = 1.0 if (not target or f.newsletter.slug in target) else 0.5
            val = min(f.score, 50.0) * weight
            if val > best:
                best, best_name = val, f.newsletter.name
        # normalize best (0..50) into 0..10
        pts = round(min(FIT_URL_CAP, best / 5.0), 1)
        return pts, f"page content best-matches {best_name}"
    except Exception as err:  # noqa: BLE001 - keep scoring robust
        return 5.0, f"page fetch failed ({err}); neutral default"


# --- identification -----------------------------------------------------------

def accounts_from_csv(paths: list[str]) -> list[Account]:
    """Aggregate sponsor rows from one or more Agent 2 CSVs into accounts."""
    merged: dict[str, Account] = {}
    for path in paths:
        p = Path(path)
        if not p.exists():
            continue
        with p.open() as fh:
            for row in csv.DictReader(fh):
                sponsor = (row.get("sponsor") or "").strip()
                if not sponsor or sponsor.lower() in {"unknown", "tldr"}:
                    continue
                acct = merged.setdefault(sponsor, Account(name=sponsor))
                acct.impressions += 1
                nl = (row.get("newsletter") or "").strip()
                if nl and nl not in acct.newsletters:
                    acct.newsletters.append(nl)
                slot = (row.get("slot") or "").strip()
                if slot and slot not in acct.slots:
                    acct.slots.append(slot)
                d = (row.get("date") or "").strip()
                if d:
                    if not acct.first_seen or d < acct.first_seen:
                        acct.first_seen = d
                    if not acct.last_seen or d > acct.last_seen:
                        acct.last_seen = d
    return list(merged.values())


def seed_accounts(spec: str) -> list[Account]:
    """Optional seed accounts: 'Name|domain' per line or comma-separated."""
    out: list[Account] = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "|" in chunk:
            name, domain = chunk.split("|", 1)
            acct = Account(name=name.strip(), domain=domain.strip())
        else:
            acct = Account(name=chunk)
        out.append(acct)
    return out


# --- scoring + tiering --------------------------------------------------------

def score_accounts(accounts: list[Account], vertical: str | None = None,
                   account_urls: dict[str, str] | None = None) -> list[Account]:
    keywords = vertical_fit_keywords(vertical) if vertical else []
    urls = account_urls or {}
    for acct in accounts:
        acct.recency_score = _recency_points(acct.last_seen)
        acct.frequency_score = min(acct.impressions, 10) / 10.0 * 40.0
        acct.breadth_score = min(len(acct.newsletters), 3) / 3.0 * 15.0
        if acct.name in urls:
            acct.fit_score, acct.fit_reason = _fit_points_from_url(urls[acct.name], vertical or "")
        else:
            vendor = known_vendor_score(acct.name, vertical)
            if vendor:
                acct.fit_score, acct.fit_reason = vendor
            elif keywords:
                acct.fit_score, acct.fit_reason = _fit_points_from_name(acct.name, keywords)
            else:
                acct.fit_score, acct.fit_reason = 5.0, "no vertical given: neutral default"
        acct.compute()
    accounts.sort(key=lambda a: -a.total)
    return accounts


# --- orchestration output -----------------------------------------------------

def next_best_action(acct: Account) -> str:
    plan = TOUCH_PLANS[acct.tier]
    return f"{plan[0]['touch']} ({plan[0]['channel']}), {plan[0]['timing']}"


def why_now_line(acct: Account, vertical_label: str) -> str:
    if not acct.impressions:
        return (f"{acct.name}: no TLDR ads on record yet. Seed the relationship "
                f"with {vertical_label} content before the pitch.")
    recency = f"most recent {acct.last_seen}"
    breadth = "/".join(acct.newsletters) if acct.newsletters else "unknown newsletters"
    return (f"{acct.name}: {acct.impressions} TLDR ad(s) across {breadth}, {recency} "
            f"(intent {acct.recency_score + acct.frequency_score:.0f}/75, fit {acct.fit_score:.0f}/10). "
            f"They already budget for this audience. Open with what changed in {vertical_label} this quarter.")


def render_plan(accounts: list[Account], vertical_label: str,
                show: int = 10) -> str:
    lines = [f"ABM Target List & Touch Plans - vertical: {vertical_label or 'all'}", ""]
    tiers = ("A", "B", "C")
    for tier in tiers:
        group = [a for a in accounts if a.tier == tier][:show]
        if not group:
            continue
        lines.append(f"TIER {tier} ({len([a for a in accounts if a.tier == tier])} accounts) "
                     f"- next: {TOUCH_PLANS[tier][0]['touch']}")
        for a in group:
            lines.append(f"  {a.name:<28} total {a.total:>5}  "
                         f"(intent {a.recency_score + a.frequency_score:.0f} "
                         f"/ breadth {a.breadth_score:.0f} / fit {a.fit_score:.0f})")
            lines.append(f"    next: {next_best_action(a)}")
            lines.append(f"    why:  {why_now_line(a, vertical_label)}")
        lines.append("")
    lines.append("TOUCH PLAN LEGEND")
    for tier in tiers:
        lines.append(f"  Tier {tier}:")
        for t in TOUCH_PLANS[tier]:
            lines.append(f"    - {t['timing']}: {t['touch']} via {t['channel']} - {t['detail']}")
    lines.append("")
    lines.append("Note: touch plans are assignments for humans to execute (ads, HubSpot emails,")
    lines.append("mail, events). This tool schedules and justifies; it never sends anything.")
    return "\n".join(lines)


def write_csv(accounts: list[Account], out_path: str) -> None:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "account", "tier", "total_score", "recency_score", "frequency_score",
            "breadth_score", "fit_score", "fit_reason", "impressions",
            "newsletters", "first_seen", "last_seen", "next_best_action",
        ])
        for a in accounts:
            writer.writerow([
                a.name, a.tier, a.total, a.recency_score, a.frequency_score,
                a.breadth_score, a.fit_score, a.fit_reason, a.impressions,
                ";".join(a.newsletters), a.first_seen, a.last_seen,
                next_best_action(a),
            ])


# --- CLI ----------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="ABM engine: identify, score, and tier accounts; assign touch plans"
    )
    parser.add_argument("--sponsors-csv", action="append", default=[],
                        help="CSV from Agent 2 (repeatable)")
    parser.add_argument("--seeds", default=None,
                        help="optional seed accounts: 'Name|domain,Name2'")
    parser.add_argument("--vertical", default=None,
                        help="vertical key or free text (e.g. 'cybersecurity')")
    parser.add_argument("--account-url", action="append", default=[],
                        help="account fit URLs as 'Account Name|https://url' (repeatable)")
    parser.add_argument("--out-csv", default="outputs/abm_accounts.csv")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args()

    accounts: list[Account] = []
    if args.sponsors_csv:
        accounts.extend(accounts_from_csv(args.sponsors_csv))
    if args.seeds:
        accounts.extend(seed_accounts(args.seeds))
    if not accounts:
        parser.error("no accounts: pass --sponsors-csv and/or --seeds")
        return 2

    urls: dict[str, str] = {}
    for spec in args.account_url:
        if "|" in spec:
            name, url = spec.split("|", 1)
            urls[name.strip()] = url.strip()

    vertical = args.vertical
    accounts = score_accounts(accounts, vertical=vertical, account_urls=urls)
    label = resolve_vertical(vertical)["label"] if vertical else "All verticals"
    plan = render_plan(accounts, label, show=args.top)

    write_csv(accounts, args.out_csv)
    if args.as_json:
        print(json.dumps({
            "vertical": label,
            "accounts": [
                {
                    "account": a.name, "tier": a.tier, "total": a.total,
                    "recency": a.recency_score, "frequency": a.frequency_score,
                    "breadth": a.breadth_score, "fit": a.fit_score,
                    "fit_reason": a.fit_reason, "impressions": a.impressions,
                    "newsletters": a.newsletters, "last_seen": a.last_seen,
                    "next_best_action": next_best_action(a),
                    "why_now": why_now_line(a, label),
                }
                for a in accounts
            ],
            "touch_plans": TOUCH_PLANS,
        }, indent=2))
    else:
        print(plan)
        print(f"\nsaved scored account list to {args.out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
