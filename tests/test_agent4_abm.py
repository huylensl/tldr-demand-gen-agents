"""Tests for the ABM engine (Agent 4 rewrite)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tldr_agents.agent4_vertical_abm.vertical_abm import (  # noqa: E402
    TOUCH_PLANS,
    Account,
    accounts_from_csv,
    render_plan,
    score_accounts,
    seed_accounts,
    why_now_line,
)
from tldr_agents.agent4_vertical_abm.verticals import (  # noqa: E402
    resolve_vertical,
    vertical_fit_keywords,
)


def _write_csv(tmp_path, rows, name="sponsors.csv"):
    p = tmp_path / name
    lines = ["date,weekday,newsletter,template,sponsor,slot,headline,url"]
    for r in rows:
        lines.append(",".join(r))
    p.write_text("\n".join(lines) + "\n")
    return str(p)


def test_identify_and_aggregate(tmp_path):
    csv = _write_csv(tmp_path, [
        ["2026-12-04", "Fri", "ai", "legacy", "AWS", "primary", "Ad 1", "https://a.co"],
        ["2026-12-02", "Wed", "ai", "legacy", "AWS", "primary", "Ad 2", "https://a.co"],
        ["2026-12-01", "Tue", "ai", "legacy", "Domo", "secondary", "Ad 3", "https://d.co"],
    ])
    accounts = accounts_from_csv([csv])
    names = {a.name for a in accounts}
    assert names == {"AWS", "Domo"}
    aws = next(a for a in accounts if a.name == "AWS")
    assert aws.impressions == 2
    assert aws.first_seen == "2026-12-02" and aws.last_seen == "2026-12-04"


def test_scoring_recency_frequency(tmp_path):
    recent = _write_csv(tmp_path, [
        ["2026-12-08", "Mon", "ai", "legacy", "HotCo", "primary", "x", "https://h.co"],
    ], name="recent.csv")
    stale = _write_csv(tmp_path, [
        ["2026-10-01", "Wed", "ai", "legacy", "OldCo", "primary", "x", "https://o.co"],
    ], name="stale.csv")
    accounts = score_accounts(
        accounts_from_csv([recent, stale]), vertical=None)
    by = {a.name: a for a in accounts}
    assert by["HotCo"].recency_score > by["OldCo"].recency_score
    assert by["HotCo"].tier in {"A", "B"}


def test_tier_thresholds():
    hot = Account(name="X", impressions=10, last_seen="2026-12-08")
    score_accounts([hot])
    # 35 recency + 40 frequency + 5 breadth(default empty->0? newsletters empty) + fit
    assert hot.tier in {"A", "B"}


def test_vertical_fit_by_name():
    accounts = [Account(name="SecureVault Security"), Account(name="Boring Co")]
    score_accounts(accounts, vertical="cybersecurity")
    by = {a.name: a for a in accounts}
    assert by["SecureVault Security"].fit_score > by["Boring Co"].fit_score


def test_touch_plan_channels_cover_jd_asks():
    a_plan = TOUCH_PLANS["A"]
    touches = " ".join(t["touch"] for t in a_plan).lower()
    channels = " ".join(t["channel"] for t in a_plan).lower()
    assert "newsletter ad" in touches          # dynamic ads
    assert "hubspot" in channels               # email nurture
    assert "mail" in touches                   # direct mail
    assert "webinar" in channels                # field events (webinar/dinner)
    assert "sdr" in channels or "sales" in touches  # sales handoff
    assert len(a_plan) >= 5


def test_why_now_line_mentions_budget_history():
    a = Account(name="AWS", impressions=10, first_seen="2026-11-01", last_seen="2026-12-04",
                newsletters=["ai"])
    line = why_now_line(a, "Cybersecurity & Compliance")
    assert "10 TLDR ad(s)" in line
    assert "budget" in line.lower()


def test_render_plan_groups_tiers():
    accounts = [
        Account(name="A1", impressions=10, last_seen="2026-12-08"),
        Account(name="B1", impressions=3, last_seen="2026-12-01"),
        Account(name="C1", impressions=1, last_seen="2026-08-01"),
    ]
    score_accounts(accounts)
    text = render_plan(accounts, "Test vertical")
    assert "TIER A" in text and "TIER C" in text
    assert "never sends anything" in text


def test_resolve_vertical_aliases():
    assert resolve_vertical("security")["label"] == "Cybersecurity & Compliance"
    assert resolve_vertical("mlops")["label"] == "AI Infrastructure & MLOps"
    assert len(vertical_fit_keywords("fintech")) > 0


def test_seed_accounts_parsing():
    seeds = seed_accounts("Acme | acme.com, WidgetCo")
    assert seeds[0].domain == "acme.com"
    assert seeds[1].name == "WidgetCo"
