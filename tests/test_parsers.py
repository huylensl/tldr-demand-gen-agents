"""Tests for the TLDR page parsers (modern homepage + legacy issues)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tldr_agents.common.tldr_page import (  # noqa: E402
    detect_template,
    parse_kf_ads,
    parse_legacy_ads,
    parse_placements,
)

HOME = (Path(__file__).resolve().parents[1] / "fixtures" / "homepage_tldr.html").read_text(
    errors="replace"
)
LEGACY_2025 = (
    Path(__file__).resolve().parents[1] / "fixtures" / "issue_tech_2025-12-01.html"
).read_text(errors="replace")
LEGACY_2026 = (
    Path(__file__).resolve().parents[1] / "fixtures" / "issue_tech_2026-12-01.html"
)


def test_detect_homepage_is_modern():
    assert detect_template(HOME) == "modern"


def test_detect_legacy():
    assert detect_template(LEGACY_2025) == "legacy"


def test_homepage_ad_parse():
    ads = parse_kf_ads(HOME)
    assert len(ads) == 1
    ad = ads[0]
    assert ad.sponsor == "Delinea"
    assert ad.slot == "primary"
    assert ad.position == 0
    assert "AI Policy" in ad.headline
    assert ad.url and ad.url.startswith("http")


def test_placement_json_parse():
    placements = parse_placements(HOME)
    assert len(placements) == 1
    p = placements[0]
    assert p["sponsor"] == "Delinea"
    assert p["headline"].startswith("Where AI Policy")
    assert p["placement_id"].startswith("delinea-")


def test_legacy_2025_ads():
    ads = parse_legacy_ads(LEGACY_2025)
    assert len(ads) == 3
    by_headline = {a.headline: a for a in ads}
    assert "🎄 Tis the season to ship faster and head home" in by_headline
    qa = by_headline["Pay for test coverage, not QA hours"]
    assert qa.slot is not None and "SecondaryPlacement" in qa.slot
    assert qa.campaign and "PayForTestCoverageNotQAHours" in qa.campaign
    # all three legacy items link out with sponsor params
    for a in ads:
        assert a.url and a.url.startswith("http")


def test_legacy_2026_aws_ad():
    if not LEGACY_2026.exists():
        pytest.skip("cached 2026-12-01 issue not present")
    ads = parse_legacy_ads(LEGACY_2026.read_text(errors="replace"))
    assert any("AWS re:Invent" in a.headline for a in ads)
    aws = next(a for a in ads if "AWS" in a.headline)
    assert aws.url and "aws.amazon.com" in aws.url


def test_homepage_has_no_issue_links():
    # Guard against the fixture being an issue page: the homepage must not
    # contain archive-style issue links
    import re

    assert not re.search(r'href="/tech/20\d\d-\d\d-\d\d"', HOME)
