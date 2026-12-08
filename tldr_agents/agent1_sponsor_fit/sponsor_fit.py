#!/usr/bin/env python3
"""Agent 1: Sponsor-Fit Matcher.

Given a product URL (or pasted marketing text), score how well it fits each
TLDR newsletter and recommend placements. Runs entirely on public TLDR data
and the vendor's own public page: no accounts, no tracking pixels.

Scoring is a transparent, hand-tuned keyword/category model. Every match
ships with its reasons so a human can audit it. It is a heuristic, not a
black box: see README "How scoring works".
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tldr_agents.common.fetch import USER_AGENT  # noqa: E402

# --------------------------------------------------------------------------
# Newsletter definitions. Descriptions are TLDR's own (tldr.tech/newsletters).
# Keyword groups are editorial judgments, documented in README.
# --------------------------------------------------------------------------


@dataclass
class Newsletter:
    name: str
    slug: str
    tagline: str
    audience: str
    keywords: dict[str, list[str]]  # theme -> keywords (any hit scores)
    strong_keywords: list[str] = field(default_factory=list)  # worth 2x


NEWSLETTERS: list[Newsletter] = [
    Newsletter(
        name="TLDR Tech",
        slug="tech",
        tagline="The most interesting stories in tech, startups, and programming",
        audience="Broad tech audience: founders, engineers, operators, investors",
        keywords={
            "tech-core": ["startup", "tech industry", "funding", "big tech", "acquisition",
                          "IPO", "chip", "semiconductor", "hardware", "consumer app",
                          "valuation", "venture", "science", "space"],
        },
        strong_keywords=["startup", "big tech", "funding"],
    ),
    Newsletter(
        name="TLDR AI",
        slug="ai",
        tagline="Launches, innovations, and research for AI, machine learning, and data science professionals",
        audience="ML engineers, AI researchers, data scientists, AI-forward technical leaders",
        keywords={
            "ai-core": ["AI", "machine learning", "ML", "LLM", "GPT", "gen AI", "generative",
                        "deep learning", "neural", "transformer", "inference", "fine-tuning",
                        "RAG", "agent", "AI agent", "prompt", "embeddings", "model"],
            "ai-data": ["data science", "dataset", "vector database", "MLOps", "training data",
                        "evaluation", "benchmark", "GPU", "compute"],
            "ai-buyers": ["AI platform", "AI infra", "model security", "AI governance"],
        },
        strong_keywords=["AI", "LLM", "machine learning", "generative", "GPT", "AI agent"],
    ),
    Newsletter(
        name="TLDR Dev",
        slug="dev",
        tagline="Curated deep dives, tools, and trends in frontend, backend, and full stack web development",
        audience="Software engineers: frontend, backend, full-stack",
        keywords={
            "dev-core": ["developer", "API", "SDK", "framework", "code", "engineering",
                         "frontend", "backend", "full stack", "JavaScript", "TypeScript",
                         "Python", "React", "open source", "CI/CD", "git", "testing",
                         "compiler", "runtime"],
            "dev-buyers": ["developer tools", "DevTools", "DX", "SDK", "docs"],
        },
        strong_keywords=["developer", "API", "SDK", "open source", "developer tools"],
    ),
    Newsletter(
        name="TLDR Information Security",
        slug="infosec",
        tagline="News, research, and tools for information security professionals",
        audience="Security engineers, CISOs, SOC teams, compliance leads",
        keywords={
            "sec-core": ["security", "zero trust", "threat", "vulnerability", "SOC",
                         "SIEM", "compliance", "SOC 2", "ISO 27001", "penetration",
                         "identity", "access management", "IAM", "encryption", "secrets",
                         "attack surface", "incident response", "ransomware", "phishing"],
            "sec-buyers": ["CISO", "security posture", "risk", "audit", "governance"],
        },
        strong_keywords=["security", "zero trust", "SOC 2", "vulnerability", "CISO", "compliance"],
    ),
    Newsletter(
        name="TLDR Product Management",
        slug="product",
        tagline="Deep dives, trends, and resources for product managers",
        audience="Product managers, product leaders, UX-adjacent PMs",
        keywords={
            "pm-core": ["product management", "roadmap", "product-led", "PLG", "user research",
                        "A/B test", "experimentation", "onboarding", "activation", "retention",
                        "product analytics", "prioritization", "user feedback", "feature"],
            "pm-buyers": ["PLG", "product analytics", "user onboarding"],
        },
        strong_keywords=["product management", "PLG", "product-led", "onboarding", "A/B test"],
    ),
    Newsletter(
        name="TLDR DevOps",
        slug="devops",
        tagline="Tools, trends, and insights for DevOps engineers",
        audience="DevOps, SRE, platform and infrastructure engineers",
        keywords={
            "ops-core": ["DevOps", "SRE", "kubernetes", "K8s", "docker", "container",
                         "CI/CD", "observability", "monitoring", "infrastructure as code",
                         "terraform", "cloud infrastructure", "AWS", "GCP", "Azure",
                         "deployment", "reliability", "uptime", "incident", "SLO"],
            "ops-buyers": ["cloud cost", "FinOps", "platform engineering"],
        },
        strong_keywords=["kubernetes", "DevOps", "SRE", "observability", "CI/CD", "Terraform"],
    ),
    Newsletter(
        name="TLDR Founders",
        slug="founders",
        tagline="Tactics, trends, and tools for startup founders and entrepreneurs",
        audience="Founders, early operators, aspiring founders",
        keywords={
            "founder-core": ["founder", "fundraising", "pre-seed", "seed", "Series A",
                             "venture capital", "bootstrapped", "startup ops", "co-founder",
                             "pitch", "runway", "cap table", "equity"],
        },
        strong_keywords=["founder", "fundraising", "seed", "venture capital"],
    ),
    Newsletter(
        name="TLDR Marketing",
        slug="marketing",
        tagline="Tactics, trends, and tools for cutting edge marketers",
        audience="Growth, demand gen, performance, and content marketers; marketing ops",
        keywords={
            "mkt-core": ["marketing", "demand generation", "demand gen", "growth", "ABM",
                         "account-based", "paid media", "SEO", "content marketing", "lifecycle",
                         "nurture", "email marketing", "attribution", "marketing analytics",
                         "conversion", "landing page", "copywriting", "brand", "GTM",
                         "go-to-market", "pipeline", "MQL", "SQL", "funnel"],
            "mkt-buyers": ["martech", "marketing automation", "CRM", "HubSpot", "Marketo"],
        },
        strong_keywords=["marketing", "demand generation", "ABM", "growth", "go-to-market", "pipeline"],
    ),
    Newsletter(
        name="TLDR Crypto",
        slug="crypto",
        tagline="The latest launches, innovations, and market moves in crypto & Web3",
        audience="Crypto-native builders, traders, and Web3 founders",
        keywords={
            "crypto-core": ["crypto", "bitcoin", "ethereum", "Web3", "blockchain", "DeFi",
                            "stablecoin", "token", "smart contract", "wallet", "on-chain",
                            "NFT", "staking", "exchange"],
        },
        strong_keywords=["crypto", "Web3", "blockchain", "bitcoin", "ethereum", "DeFi"],
    ),
    Newsletter(
        name="TLDR Fintech",
        slug="fintech",
        tagline="Innovations and trends in financial markets and technology",
        audience="Fintech builders, financial services professionals, payments and banking teams",
        keywords={
            "fin-core": ["fintech", "payments", "banking", "lending", "payments API",
                         "card issuing", "treasury", "compliance finance", "KYC", "AML",
                         "neobank", "insurtech", "regulatory", "capital markets",
                         "fraud", "underwriting", "BNPL", "remittance"],
        },
        strong_keywords=["fintech", "payments", "banking", "lending", "KYC", "fraud"],
    ),
    Newsletter(
        name="TLDR IT",
        slug="it",
        tagline="News and trends in IT strategy, information security, and cloud computing",
        audience="IT managers, IT directors, sysadmins, enterprise IT buyers",
        keywords={
            "it-core": ["IT management", "helpdesk", "MDM", "endpoint", "procurement",
                        "vendor management", "IT budget", "SaaS management", "help desk",
                        "IT operations", "enterprise IT", "Active Directory", "SSO"],
            "it-sec": ["security patch", "zero-day", "CVE", "endpoint security"],
        },
        strong_keywords=["IT management", "enterprise IT", "SSO", "MDM", "SaaS management"],
    ),
    Newsletter(
        name="TLDR Data",
        slug="data",
        tagline="Big data, data science and data engineering",
        audience="Data engineers, analytics engineers, data scientists, analytics leaders",
        keywords={
            "data-core": ["data engineering", "ETL", "ELT", "data pipeline", "warehouse",
                          "Snowflake", "dbt", "Airflow", "spark", "analytics", "BI",
                          "data quality", "data governance", "streaming", "Kafka",
                          "real-time", "reverse ETL", "data lake", "lakehouse"],
        },
        strong_keywords=["data engineering", "ETL", "data warehouse", "Snowflake", "dbt", "Airflow"],
    ),
    Newsletter(
        name="TLDR Design",
        slug="design",
        tagline="Tools, trends, and inspiration for designers",
        audience="Product designers, UX/UI designers, design leads",
        keywords={
            "design-core": ["design", "UX", "UI", "Figma", "design system", "prototyping",
                            "accessibility", "user experience", "interface", "typography",
                            "design tool"],
        },
        strong_keywords=["UX", "UI", "Figma", "design system"],
    ),
]

# --------------------------------------------------------------------------
# Input analysis
# --------------------------------------------------------------------------

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how", "in",
    "into", "is", "it", "of", "on", "or", "that", "the", "their", "this", "to",
    "we", "what", "with", "your", "you", "our", "can", "will", "who", "help",
}


@dataclass
class Profile:
    source: str
    title: str = ""
    text: str = ""
    terms: list[str] = field(default_factory=list)
    title_lower: str = ""
    text_lower: str = ""


def _tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[A-Za-z][A-Za-z\-\+/]{2,}", text) if t.lower() not in _STOPWORDS]


def profile_from_url(url: str, timeout: int = 30) -> Profile:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    title_m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
    title = _clean_text(title_m.group(1)) if title_m else url
    text = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return Profile(source=url, title=title, text=text, title_lower=title.lower(), text_lower=text.lower())


def profile_from_text(label: str, text: str) -> Profile:
    return Profile(source=label, title=label, text=text, title_lower=label.lower(), text_lower=text.lower())


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _count_hits(profile: Profile, phrase: str) -> int:
    """Count phrase occurrences in the profile text (case-insensitive, word-bounded).

    A phrase hit in the page <title> or <h1>-adjacent copy counts double:
    that's how the vendor describes themselves, not passing mentions.
    """
    needle = re.escape(phrase.lower())
    body = len(re.findall(r"\b" + needle + r"\b", profile.text_lower))
    head = len(re.findall(r"\b" + needle + r"\b", profile.title_lower)) if profile.title_lower else 0
    return body + 2 * head


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------


@dataclass
class Fit:
    newsletter: Newsletter
    score: float
    matched: list[tuple[str, int]]  # (keyword, weighted hits)
    reasons: list[str]


def score_newsletter(profile: Profile, nl: Newsletter) -> Fit:
    matched: list[tuple[str, int]] = []
    reasons: list[str] = []
    total = 0.0

    for theme, keywords in nl.keywords.items():
        for kw in keywords:
            hits = _count_hits(profile, kw)
            if not hits:
                continue
            weight = 2.0 if kw in nl.strong_keywords else 1.0
            gained = hits * weight
            total += gained
            matched.append((kw, int(gained)))

    # If nothing matched at all, look for looser token overlap so the output
    # never silently zeros out on products TLDR's audience buys anyway.
    if not matched:
        tokens = _tokenize(profile.text)[:80]
        token_hits = sum(1 for t in tokens if any(t.lower() in k.lower() for k in nl.strong_keywords))
        total = min(token_hits * 0.4, 2.0)

    # Audience bonus: does the copy address the same buyer TLDR's audience is?
    buyer_words = {
        "engineer": ["developer", "engineer", "engineering teams", "for developers"],
        "security-team": ["security teams", "security leaders", "CISO"],
        "ml-team": ["data science teams", "ML teams", "AI teams"],
        "it-team": ["IT teams", "IT leaders", "sysadmin"],
        "marketer": ["marketers", "marketing teams", "growth teams"],
        "founder": ["founders", "startup founders"],
        "designer": ["designers", "design teams"],
    }
    for audience_label, phrases in buyer_words.items():
        if any(_count_hits(profile, p) for p in phrases):
            if (audience_label == "engineer" and nl.slug == "dev") or \
               (audience_label == "security-team" and nl.slug == "infosec") or \
               (audience_label == "ml-team" and nl.slug in {"ai", "data"}) or \
               (audience_label == "it-team" and nl.slug == "it") or \
               (audience_label == "marketer" and nl.slug == "marketing") or \
               (audience_label == "founder" and nl.slug == "founders") or \
               (audience_label == "designer" and nl.slug == "design"):
                total += 3.0
                reasons.append(f"audience match: copy addresses {audience_label.replace('-', ' ')}")

    matched.sort(key=lambda x: -x[1])
    for kw, hits in matched[:6]:
        reasons.append(f"keyword hit: {kw!r} x{hits}")

    return Fit(newsletter=nl, score=round(total, 1), matched=matched, reasons=reasons)


def rank(profile: Profile, top: int = 6) -> list[Fit]:
    fits = [score_newsletter(profile, nl) for nl in NEWSLETTERS]
    fits.sort(key=lambda f: -f.score)
    return fits[:top]


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------


def render(fits: list[Fit], profile: Profile) -> str:
    lines: list[str] = []
    lines.append("TLDR Sponsor-Fit Report")
    lines.append(f"Input: {profile.source}")
    if profile.title and profile.title != profile.source:
        lines.append(f"Page title: {profile.title}")
    lines.append("")
    lines.append("Top placements, best first:")
    for i, fit in enumerate(fits, 1):
        verdict = "STRONG" if fit.score >= 8 else ("GOOD" if fit.score >= 4 else ("WEAK" if fit.score > 0 else "NO FIT"))
        lines.append(f"\n{i}. {fit.newsletter.name}  [{verdict}  score {fit.score}]")
        lines.append(f"   Audience: {fit.newsletter.audience}")
        for reason in fit.reasons[:4]:
            lines.append(f"   - {reason}")
        if not fit.reasons:
            lines.append("   - no keyword overlap found; this placement would be a stretch")
    lines.append("")
    lines.append("Scores are heuristic keyword/audience matches against each newsletter's")
    lines.append("declared audience. Verify fit with TLDR's media kit before booking.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Score product/TLDR newsletter fit")
    parser.add_argument("--url", help="public product page URL")
    parser.add_argument("--text", help="or paste marketing text (use - for stdin)")
    parser.add_argument("--label", default="pasted input", help="label for pasted input")
    parser.add_argument("--top", type=int, default=6)
    parser.add_argument("--json", dest="as_json", action="store_true", help="emit JSON")
    args = parser.parse_args()

    if args.url:
        profile = profile_from_url(args.url)
    elif args.text == "-":
        profile = profile_from_text(args.label, sys.stdin.read())
    elif args.text:
        profile = profile_from_text(args.label, args.text)
    else:
        parser.error("provide --url or --text")
        return 2

    fits = rank(profile, top=args.top)
    if args.as_json:
        print(json.dumps({
            "input": profile.source,
            "title": profile.title,
            "rankings": [
                {
                    "newsletter": f.newsletter.name,
                    "slug": f.newsletter.slug,
                    "score": f.score,
                    "matched": f.matched,
                    "reasons": f.reasons,
                }
                for f in fits
            ],
        }, indent=2))
    else:
        print(render(fits, profile))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
