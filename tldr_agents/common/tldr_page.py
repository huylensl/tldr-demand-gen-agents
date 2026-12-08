#!/usr/bin/env python3
"""Parsers for TLDR issue pages (public HTML), shared by all agents.

Two page templates exist in the wild:

1. Modern template (late 2026): ``kf-ad`` markup + embedded
   ``"placement":{...}`` JSON with sponsor, headline, body, and
   slot/position metadata.
2. Legacy template (2025 and earlier): ``(Sponsor)`` headings with
   ``utm_content=<slot>`` tracking parameters. Some story headlines are
   also marked ``(Sponsor)`` when a story is sponsored; these are
   classified separately by presence of an ad link with utm params.

Both parsers work on plain HTTP responses, no JavaScript required.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Optional

# --- shared helpers ----------------------------------------------------------

_WS_RE = re.compile(r"\s+")


def _clean(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", " ", fragment)
    text = html.unescape(text)
    return _WS_RE.sub(" ", text).strip()


# --- modern template ---------------------------------------------------------


@dataclass
class Ad:
    sponsor: str
    headline: str
    body: Optional[str] = None
    cta_text: Optional[str] = None
    url: Optional[str] = None
    slot: Optional[str] = None
    position: Optional[int] = None


_KF_AD_RE = re.compile(
    r'(<article[^>]*class="[^"]*\bkf-ad\b[^"]*"[^>]*>.*?</article>)', re.S
)
_SPONSOR_LABEL_RE = re.compile(r'aria-label="Sponsored by ([^"]+)"')
_SLOT_RE = re.compile(r'data-placement-slot="([^"]+)"')
_POSITION_RE = re.compile(r'data-placement-position="(\d+)"')
_PILL_RE = re.compile(r'<span class="kf-ad-pill">([^<]+)</span>')
_TITLE_RE = re.compile(r'<h3 class="kf-row-title kf-ad-title"><a href="([^"]+)"[^>]*>(.*?)</a>', re.S)
_BODY_RE = re.compile(r'<p class="kf-ad-body">(.*?)</p>', re.S)
_CTA_RE = re.compile(r'<a class="kf-ad-cta"[^>]*>(.*?)</a>', re.S)


def parse_kf_ads(page: str) -> list[Ad]:
    """Parse ads from the modern (kf-ad) template."""
    ads: list[Ad] = []
    for match in _KF_AD_RE.finditer(page):
        blob = match.group(1)
        # attributes live on the opening <article> tag, inside the capture
        opening = blob[: blob.index(">") + 1]
        sponsor = None
        label = _SPONSOR_LABEL_RE.search(opening)
        if label:
            sponsor = label.group(1)
        if not sponsor:
            pill = _PILL_RE.search(blob)
            sponsor = pill.group(1) if pill else "unknown"
        title = _TITLE_RE.search(blob)
        slot = _SLOT_RE.search(opening)
        position = _POSITION_RE.search(opening)
        body_m = _BODY_RE.search(blob)
        cta_m = _CTA_RE.search(blob)
        ads.append(
            Ad(
                sponsor=sponsor,
                headline=_clean(title.group(2)) if title else "",
                body=_clean(body_m.group(1)) if body_m else None,
                cta_text=_clean(cta_m.group(1)) if cta_m else None,
                url=title.group(1) if title else None,
                slot=slot.group(1) if slot else None,
                position=int(position.group(1)) if position else None,
            )
        )
    return ads


# --- embedded placement JSON -------------------------------------------------

_PLACEMENT_BLOCK_RE = re.compile(r'\\"placement\\":\{')
_PLACEMENT_ID_RE = re.compile(r'\\"id\\":\\"([^"\\]+?)\\"')
_SPONSOR_FIELD_RE = re.compile(r'\\"sponsor\\":\\"([^"\\]+?)\\"')
_HEADLINE_RE = re.compile(r'\\"headline\\":\\"([^"\\]+?)\\"')
_UNESCAPE = {"\\n": "\n", '\\"': '"', "\\\\": "\\", "\\/": "/"}


def _unescape_text(raw: str) -> str:
    for esc, ch in _UNESCAPE.items():
        raw = raw.replace(esc, ch)
    return raw


def parse_placements(page: str) -> list[dict[str, str]]:
    """Extract (sponsor, headline, placement_id) from embedded JSON blobs."""
    out: list[dict[str, str]] = []
    for m in _PLACEMENT_BLOCK_RE.finditer(page):
        seg = page[m.end(): m.end() + 2000]
        pid = _PLACEMENT_ID_RE.search(seg)
        sponsor = _SPONSOR_FIELD_RE.search(seg)
        headline = _HEADLINE_RE.search(seg)
        out.append(
            {
                "placement_id": _unescape_text(pid.group(1)) if pid else "",
                "sponsor": _unescape_text(sponsor.group(1)) if sponsor else "",
                "headline": _unescape_text(headline.group(1)) if headline else "",
            }
        )
    return out


# --- legacy template ---------------------------------------------------------


@dataclass
class LegacyAd:
    headline: str
    url: Optional[str]
    slot: Optional[str]
    campaign: Optional[str]


_ANCHOR_RE = re.compile(r'<a\b[^>]*?href="([^"]+)"', re.S)
_UTM_CONTENT_RE = re.compile(r"utm_content=([^&\"#]+)")
_UTM_CAMPAIGN_RE = re.compile(r"utm_campaign=([^&\"#]+)")
_UTM_SOURCE_RE = re.compile(r"utm_source=([^&\"#]+)")
_H3_SPONSOR_RE = re.compile(r"<h3[^>]*>([^<]*?)\(Sponsor\)</h3>")
_DOMAIN_RE = re.compile(r"https?://([^/\"?]+)")


def _link_domain(url: str) -> Optional[str]:
    m = _DOMAIN_RE.match(url)
    return m.group(1).removeprefix("www.") if m else None


def parse_legacy_ads(page: str) -> list[LegacyAd]:
    """Parse legacy-template sponsor blocks.

    In the legacy template every ``<h3>... (Sponsor)</h3>`` is an ad
    headline. The headline link (wrapping the h3) carries whatever tracking
    the sponsor chose: sometimes utm_*, sometimes vendor params like
    ``trk=``/``sc_channel=``. Slot info is best-effort.
    """
    ads: list[LegacyAd] = []
    for m in _H3_SPONSOR_RE.finditer(page):
        h3_start = m.start()
        headline = _clean(m.group(1))
        # the anchor that opens before the h3 and closes after it
        url: Optional[str] = None
        for a in _ANCHOR_RE.finditer(page, 0, h3_start):
            if page.find("</a>", a.end(), h3_start) == -1:
                url = a.group(1)
                break
        slot = campaign = None
        if url:
            utm_content = _UTM_CONTENT_RE.search(url)
            utm_campaign = _UTM_CAMPAIGN_RE.search(url)
            if utm_campaign:
                campaign = _unescape_text(utm_campaign.group(1))
            if utm_content:
                candidate = _unescape_text(utm_content.group(1))
                if candidate.lower() not in {"tldr", "tldrnewsletter"}:
                    slot = candidate
        ads.append(LegacyAd(headline=headline, url=url, slot=slot, campaign=campaign))
    return ads


def detect_template(page: str) -> str:
    if "kf-ad" in page or '"placement":{' in page:
        return "modern"
    if "(Sponsor)" in page:
        return "legacy"
    return "unknown"
