"""Tests for the sponsor-fit scorer and the pre-flight checker."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tldr_agents.agent1_sponsor_fit.sponsor_fit import (  # noqa: E402
    NEWSLETTERS,
    profile_from_text,
    rank,
)
from tldr_agents.agent3_copy_preflight.copy_preflight import preflight  # noqa: E402


def test_ai_product_ranks_ai_first():
    profile = profile_from_text("test", "Our platform helps ML teams fine-tune LLMs and run inference faster. Built for AI researchers and data science teams.")
    fits = rank(profile, top=3)
    assert fits[0].newsletter.slug == "ai"
    assert fits[0].score > 5


def test_security_product_ranks_infosec_first():
    profile = profile_from_text("test", "Agent security for AI policy enforcement. Runtime authorization checks what every agent can access, with SOC 2 compliance reporting for security teams.")
    fits = rank(profile, top=3)
    assert fits[0].newsletter.slug == "infosec"


def test_devtool_ranks_dev_first():
    profile = profile_from_text("test", "An open source framework for developers: type-safe SDKs, API clients, and CI/CD integrations for engineering teams.")
    fits = rank(profile, top=3)
    assert fits[0].newsletter.slug in {"dev", "devops"}


def test_crypto_product_ranks_crypto():
    profile = profile_from_text("test", "Institutional crypto trading API with on-chain settlement, staking, and wallet infrastructure for Web3 teams.")
    fits = rank(profile, top=3)
    assert fits[0].newsletter.slug == "crypto"


def test_all_newsletters_have_required_fields():
    for nl in NEWSLETTERS:
        assert nl.name and nl.slug and nl.audience and nl.keywords


def test_preflight_clean_ad_passes():
    r = preflight(
        headline="Where AI policy meets runtime",
        body="Half of companies with AI policies never check agent access in real time. Delinea shows how runtime authorization decides each action before it runs.",
        cta="Read more here",
        slot="primary",
        sponsor="Delinea",
    )
    assert r.passed is True
    blocking = [c for c in r.checks if not c.ok and c.severity == "must"]
    assert blocking == []


def test_preflight_catches_long_headline_and_em_dash():
    r = preflight(
        headline="This headline has an em dash — inside",
        body="Body",
        cta="OK",
    )
    names = [c.name for c in r.checks if not c.ok and c.severity == "must"]
    assert "em dashes" in names

    r2 = preflight(
        headline="This is a way too long headline that keeps going and going past sixty characters for sure",
        body="Body",
        cta="OK",
    )
    names2 = [c.name for c in r2.checks if not c.ok and c.severity == "must"]
    assert "headline length" in names2


def test_preflight_flags_unbacked_percent_claim():
    r = preflight(
        headline="Boost pipeline by 340%",
        body="We 10x your demo booked rate with no effort.",
        cta="Learn more",
    )
    hygiene = next(c for c in r.checks if c.name == "claim hygiene")
    assert hygiene.ok is False
