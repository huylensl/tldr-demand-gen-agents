"""Tests for the vertical ABM playbook generator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tldr_agents.agent4_vertical_abm.vertical_abm import (  # noqa: E402
    CAMAZINE_GOALS,
    PLACEMENTS,
    VERTICALS,
    WEEK_SEQUENCE,
    build_playbook,
    _classify_vertical,
)


def test_classifies_cybersecurity():
    assert _classify_vertical("agent security for SOC teams, SOC 2 compliance") == "cybersecurity"


def test_classifies_ai_infra():
    assert _classify_vertical("GPU inference platform for training and serving LLMs") == "ai-infrastructure"


def test_classifies_fintech():
    assert _classify_vertical("payments API with KYC checks for neobanks") == "fintech"


def test_unknown_input_falls_back():
    assert _classify_vertical("a totally unrelated string") == "developer-tools"


def test_playbook_shape():
    pb = build_playbook("cybersecurity platform for security teams")
    assert pb.vertical == "cybersecurity"
    assert len(pb.weeks) == 5
    assert len(pb.newsletters) == 3
    # TLDR's primary placement spec flows into the week plan
    primary_weeks = [w for w in pb.weeks if "Primary" in w["placement"]]
    assert primary_weeks and primary_weeks[0]["word_limit"] == 100
    assert primary_weeks[0]["cta_slots"] == 3


def test_playbook_with_sponsor_csv(tmp_path):
    csv = tmp_path / "sponsors.csv"
    csv.write_text(
        "date,weekday,newsletter,template,sponsor,slot,headline,url\n"
        "2026-12-01,Tue,ai,legacy,AWS,unspecified,Fake ad,https://example.com\n"
        "2026-12-02,Wed,ai,legacy,AWS,unspecified,Another ad,https://example.com\n"
        "2026-12-03,Thu,ai,legacy,Domo,unspecified,Third ad,https://example.com\n"
    )
    pb = build_playbook("cybersecurity", sponsor_csv=str(csv), top_accounts=2)
    assert pb.accounts[0]["account"] == "AWS"
    assert pb.accounts[0]["impressions"] == 2
    assert len(pb.sales_handoff) == 2
    assert "AWS" in pb.sales_handoff[0]


def test_placement_specs_match_tldr():
    assert PLACEMENTS["primary"]["words"] == 100
    assert PLACEMENTS["primary"]["ctas"] == 3
    assert PLACEMENTS["secondary"]["words"] == 50
    assert PLACEMENTS["quick-links"]["words"] == 30


def test_verticals_have_required_keys():
    for name, cfg in VERTICALS.items():
        assert cfg["label"] and cfg["audience"] and cfg["newsletters"] and cfg["buy_signals"]
