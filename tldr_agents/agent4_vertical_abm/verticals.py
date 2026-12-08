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


# Well-known vendors per vertical, for account-name fit scoring when the
# account's name doesn't literally contain a vertical keyword (e.g. Snyk,
# Delinea, Wiz are security vendors, but the string 'security' isn't in
# 'Snyk'). Curated, public knowledge, and editable.
KNOWN_VENDORS: dict[str, dict[str, float]] = {
    "cybersecurity": {"snyk": 8.0, "delinea": 8.0, "wiz": 8.0, "crowdstrike": 9.0,
                      "okta": 7.5, "vanta": 8.0, "drata": 8.0, "sentry": 6.0,
                      "cloudflare": 6.0, "aqua": 6.0, "chainguard": 8.0},
    "ai-infrastructure": {"fireworks": 8.0, "neo4j": 7.5, "domo": 6.0, "modal": 8.0,
                          "together ai": 9.0, "groq": 8.0, "pinecone": 8.5,
                          "weaviate": 8.5, "langchain": 8.5, "hugging": 8.5},
    "developer-tools": {"buildkite": 8.0, "github": 9.0, "gitlab": 8.5, "vercel": 8.5,
                        "netlify": 8.0, "cursor": 8.0, "linear": 8.0, "postman": 8.5,
                        "jetbrains": 8.5, "sourcegraph": 8.0},
    "fintech": {"stripe": 9.0, "plaid": 9.0, "melio": 8.0, "ramp": 8.0, "brex": 8.5,
                "marqeta": 8.5, "wise": 7.0},
    "data-engineering": {"snowflake": 9.0, "databricks": 9.0, "dbt": 9.0,
                         "fivetran": 8.5, "airbyte": 8.0, "confluent": 8.5,
                         "starburst": 8.0, "clickhouse": 8.0},
    "product-led-saas": {"amplitude": 8.5, "mixpanel": 8.5, "pendo": 8.0,
                         "appcues": 8.0, "winsome": 6.0},
}


def known_vendor_score(name: str, vertical: str | None) -> tuple[float, str] | None:
    """If the account is a well-known vendor for this vertical, return its
    fit score; otherwise None."""
    if not vertical:
        return None
    vmap = KNOWN_VENDORS.get(_key(vertical), {})
    low = (name or "").strip().lower()
    for frag, pts in vmap.items():
        if frag in low:
            return pts, f"known {resolve_vertical(vertical)['label'].lower()} vendor"
    return None


def _key(vertical: str) -> str:
    """Resolve a vertical string to its canonical key."""
    resolved = resolve_vertical(vertical)
    for k, cfg in VERTICALS.items():
        if cfg is resolved:
            return k
    return "developer-tools"


def vertical_fit_keywords(vertical: str | None) -> list[str]:
    """Keyword list used to score account-name fit for a vertical."""
    return resolve_vertical(vertical)["buy_signals"]
