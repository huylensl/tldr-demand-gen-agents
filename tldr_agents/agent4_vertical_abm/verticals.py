#!/usr/bin/env python3
"""Vertical definitions shared by Agent 4 (and available to others).

The vertical map is editorial: which TLDR newsletters and audience
segments belong to each vertical. Derived from TLDR's own audience
taxonomy (advertise.tldr.tech/audiences) and newsletter lineup.
"""

from __future__ import annotations

VERTICALS: dict[str, dict] = {
    "cybersecurity": {
        "label": "Cybersecurity & Compliance",
        "newsletters": ["infosec", "it", "tech"],
        "audience": "security engineers, CISOs, IT leaders",
        "buy_signals": ["SOC 2", "ISO 27001", "zero trust", "penetration", "compliance",
                        "threat", "vulnerability", "IAM", "encryption", "security"],
    },
    "ai-infrastructure": {
        "label": "AI Infrastructure & MLOps",
        "newsletters": ["ai", "data", "devops"],
        "audience": "ML engineers, platform teams, data scientists",
        "buy_signals": ["GPU", "inference", "model", "MLOps", "vector", "training",
                        "LLM", "fine-tuning", "RAG", "AI"],
    },
    "developer-tools": {
        "label": "Developer Tools & DevEx",
        "newsletters": ["dev", "tech", "devops"],
        "audience": "software engineers, platform engineers",
        "buy_signals": ["SDK", "API", "CI/CD", "open source", "framework", "developer",
                        "DX", "git", "testing"],
    },
    "fintech": {
        "label": "Fintech & Payments",
        "newsletters": ["fintech", "tech", "it"],
        "audience": "fintech builders, payments product teams",
        "buy_signals": ["payments", "banking", "KYC", "lending", "compliance", "fraud",
                        "fintech", "card", "treasury"],
    },
    "data-engineering": {
        "label": "Data Engineering & Analytics",
        "newsletters": ["data", "ai", "devops"],
        "audience": "data engineers, analytics leaders",
        "buy_signals": ["ETL", "warehouse", "pipeline", "dbt", "Snowflake", "Airflow",
                        "Kafka", "analytics", "BI", "streaming"],
    },
    "product-led-saas": {
        "label": "Product-led SaaS",
        "newsletters": ["product", "tech", "marketing"],
        "audience": "product managers, growth teams",
        "buy_signals": ["PLG", "onboarding", "activation", "retention", "A/B test",
                        "product-led", "user feedback", "experimentation"],
    },
}

_ALIASES = {
    "security": "cybersecurity",
    "infosec": "cybersecurity",
    "ai": "ai-infrastructure",
    "mlops": "ai-infrastructure",
    "devtools": "developer-tools",
    "dev": "developer-tools",
    "fintech": "fintech",
    "payments": "fintech",
    "data": "data-engineering",
    "plg": "product-led-saas",
    "product": "product-led-saas",
}


def resolve_vertical(text: str | None) -> dict:
    """Return the vertical config for a key, alias, or free text."""
    if not text:
        return VERTICALS["developer-tools"]
    low = text.strip().lower()
    if low in VERTICALS:
        return VERTICALS[low]
    if low in _ALIASES:
        return VERTICALS[_ALIASES[low]]
    # free text: pick the vertical with the most keyword hits
    best, best_hits = None, -1
    for key, cfg in VERTICALS.items():
        hits = sum(1 for s in cfg["buy_signals"] if s.lower() in low)
        if low.replace("-", " ") in key.replace("-", " ") or key in low:
            hits += 3
        if hits > best_hits:
            best, best_hits = key, hits
    return VERTICALS[best or "developer-tools"]


def vertical_fit_keywords(vertical: str | None) -> list[str]:
    """Keyword list used to score account-name fit for a vertical."""
    return resolve_vertical(vertical)["buy_signals"]
