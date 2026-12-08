#!/usr/bin/env python3
"""Agent 3: TLDR Ad Copy Pre-Flight.

Validates a draft ad against the conventions visible in real TLDR sponsor
ads (see fixtures/). Checks the mechanics a busy sponsor most often gets
wrong: length, CTA phrasing, voice, claim hygiene, and slot fit.

Rules are derived from TLDR's actual running ads and public examples; each
check cites where it came from in the README.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field

# --- thresholds (documented in README) ---------------------------------------

HEADLINE_MAX = 60          # kf-ad titles in the wild run 25-60 chars
BODY_MAX = 200             # kf-ad bodies run 120-200 chars
CTA_MAX = 30               # "Read more here" style CTAs stay under this
EM_DASH = "—"              # TLDR copy avoids em dashes (house style)
BANNED_PHRASES = [
    "revolutionary", "game-changer", "game changing", "best-in-class",
    "world-class", "cutting-edge", "seamless", "next-generation",
    "synergy", "leverage", "utilize", "unleash", "disrupt",
]
WORDS_TO_NUMBERS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
}

# Slots available on TLDR (from media kit + observed placements)
SLOTS = {
    "primary": {"desc": "lead ad at top of the issue", "headline_max": 60, "body_max": 200},
    "secondary": {"desc": "second ad slot", "headline_max": 55, "body_max": 180},
    "footer": {"desc": "footer/classified-style slot", "headline_max": 60, "body_max": 160},
}


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    severity: str = "warn"  # "must" or "warn"


@dataclass
class Report:
    checks: list[Check] = field(default_factory=list)

    def add(self, name: str, ok: bool, detail: str, severity: str = "warn") -> None:
        self.checks.append(Check(name, ok, detail, severity))

    @property
    def passed(self) -> bool:
        return all(c.ok or c.severity == "warn" for c in self.checks)

    def render(self) -> str:
        lines = ["TLDR Ad Pre-Flight", ""]
        for c in self.checks:
            mark = "PASS" if c.ok else ("FAIL" if c.severity == "must" else "SOFT")
            lines.append(f"[{mark}] {c.name}: {c.detail}")
        blocked = [c for c in self.checks if not c.ok and c.severity == "must"]
        lines.append("")
        if blocked:
            lines.append(f"{len(blocked)} blocking issue(s). Fix before submitting.")
        else:
            lines.append("No blocking issues. Soft flags are judgment calls.")
        return "\n".join(lines)


def _strip_pipes(text: str) -> str:
    return re.sub(r"\s*\|\s*", " ", text).strip()


def preflight(headline: str, body: str, cta: str, slot: str = "primary",
              sponsor: str = "") -> Report:
    r = Report()
    slot_cfg = SLOTS.get(slot, SLOTS["primary"])
    headline = _strip_pipes(headline or "")
    body = _strip_pipes(body or "")
    cta = _strip_pipes(cta or "")

    # 1. Headline length
    if len(headline) == 0:
        r.add("headline present", False, "headline is empty", "must")
    elif len(headline) > slot_cfg["headline_max"]:
        r.add("headline length", False,
              f"{len(headline)} chars, limit {slot_cfg['headline_max']} for {slot}", "must")
    else:
        r.add("headline length", True, f"{len(headline)} chars")

    # 2. Body length
    if len(body) > slot_cfg["body_max"]:
        r.add("body length", False,
              f"{len(body)} chars, limit {slot_cfg['body_max']} for {slot}", "must")
    else:
        r.add("body length", True, f"{len(body)} chars")

    # 3. CTA
    if not cta:
        r.add("cta present", False, "every TLDR ad has a CTA line", "must")
    elif len(cta) > CTA_MAX:
        r.add("cta length", False, f"{len(cta)} chars, keep under {CTA_MAX}", "must")
    else:
        r.add("cta length", True, f"{len(cta)} chars")

    # 4. Em dashes (house style: no em dashes anywhere)
    for label, piece in (("headline", headline), ("body", body), ("cta", cta)):
        if EM_DASH in piece:
            r.add("em dashes", False, f"em dash in {label}: use comma or colon", "must")

    # 5. Banned hype words
    low = f"{headline} {body} {cta}".lower()
    hits = [w for w in BANNED_PHRASES if w in low]
    if hits:
        r.add("hype words", False, f"found: {', '.join(hits)}", "warn")
    else:
        r.add("hype words", True, "none found")

    # 6. Claim hygiene: unexplained numbers (%, X) need a baseline nearby
    pct_numbers = re.findall(r"\d+(?:\.\d+)?\s?%", f"{headline} {body}")
    if pct_numbers:
        has_baseline = bool(re.search(
            r"from|baseline|previously|used to|up from|improve[sd]?", f"{headline} {body}", re.I))
        if has_baseline:
            r.add("claim hygiene", True, "percent claims carry a baseline phrase")
        else:
            r.add("claim hygiene", False,
                  f"percent claim(s) {pct_numbers} without a baseline: say what it's measured from", "warn")
    else:
        r.add("claim hygiene", True, "no percent claims to verify")

    # 7. Sentence case (TLDR headlines use sentence case, not Title Case)
    words = headline.split()
    if len(words) > 3:
        cap_first = sum(1 for w in words[1:] if w[:1].isupper() and w.isalpha())
        if cap_first > len(words) // 2:
            r.add("sentence case", False, "headline looks like Title Case; TLDR uses sentence case", "warn")

    # 8. Sponsor name present in the ad (TLDR ads name the sponsor)
    if sponsor:
        if sponsor.lower() in f"{headline} {body} {cta}".lower():
            r.add("sponsor named", True, f"'{sponsor}' appears in the copy")
        else:
            r.add("sponsor named", False, f"ad never names '{sponsor}'; TLDR ads name the sponsor in copy", "warn")

    return r


def main() -> int:
    parser = argparse.ArgumentParser(description="Pre-flight a TLDR ad draft")
    parser.add_argument("--headline", required=True)
    parser.add_argument("--body", required=True)
    parser.add_argument("--cta", default="")
    parser.add_argument("--slot", default="primary", choices=sorted(SLOTS))
    parser.add_argument("--sponsor", default="")
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args()

    report = preflight(args.headline, args.body, args.cta, args.slot, args.sponsor)
    if args.as_json:
        print(json.dumps({
            "passed": report.passed,
            "checks": [
                {"name": c.name, "ok": c.ok, "severity": c.severity, "detail": c.detail}
                for c in report.checks
            ],
        }, indent=2))
    else:
        print(report.render())
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
