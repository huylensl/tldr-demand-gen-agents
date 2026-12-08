# TLDR Demand Gen Agents

Three small, working agents for people advertising in TLDR newsletters. They run on public data only, need no API keys, and take about five minutes to set up.

Built by Hugh Le, who runs demand generation (paid media, ABM, pipeline attribution) at Telnyx. This repo is the working example behind the idea: the fastest way to show a media company you understand their sponsors is to build the tool their sponsors wish existed.

## Why this exists

TLDR's sponsors face the same three questions every time they plan a newsletter campaign:

1. **Which newsletter should we buy?** Thirteen newsletters, overlapping audiences, no easy way to score fit before spending.
2. **Who else is buying, and how often?** Sponsor inventory is public (every issue shows its ads) but scattered across daily archives.
3. **What does a good ad look like here?** TLDR ads have a distinct shape: short headline, one tight paragraph, plain CTA. Most drafts arrive too long or too hyped.

Each agent answers one of these. Run them in order: score the fit, check the inventory, clean the copy.

## The three agents

### Agent 1: Sponsor-Fit Matcher

Paste a product URL (or marketing copy) and get a scored ranking across all 13 TLDR newsletters: AI, Dev, Information Security, Tech, Product, DevOps, Founders, Marketing, Crypto, Fintech, IT, Data, Design.

**Output:** ranked list with a score, matched keywords, and reasons for each newsletter. Strong/Good/Weak/No-Fit verdicts.

```bash
# From a public product page
python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --url "https://www.delinea.com/products/delinea-platform"

# Or paste text directly
echo "Developer-first observability for Kubernetes teams" | \
  python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --text - --label "Acme Observability"

# Machine-readable
python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --url "https://example.com" --json
```

**How scoring works (the honest version):**

- Every newsletter has a hand-built keyword map (themes like `sec-core`, `ai-buyers`) with editorial weights. Strong keywords (e.g. "security", "LLM") count double.
- Hits in the page `<title>` count double again: that's how the vendor describes themselves, not a passing mention.
- If the copy explicitly addresses an audience ("for developers", "security teams"), that newsletter gets an audience bonus.
- If nothing matches, a loose token-overlap fallback produces a low-but-nonzero score rather than a silent zero.
- Every score ships with its matched keywords and reasons. It is a transparent heuristic, not a black box. Sanity-check a pick against [TLDR's media kit](https://kit.tldr.tech) before booking.

**Verified against reality:** Delinea (a current TLDR sponsor) scores #1 Information Security and #2 AI, matching where their ads actually run.

### Agent 2: Inventory & Cadence Miner

Crawl TLDR's public issue archives for any newsletter and date range. Output: a CSV of every sponsor ad seen (date, weekday, slot, sponsor, headline, link) plus a share-of-voice summary.

```bash
# Six weeks of TLDR AI sponsors
python3 tldr_agents/agent2_inventory_miner/inventory_miner.py \
  --newsletter ai --start 2026-10-27 --end 2026-12-04 \
  --out outputs/ai_6wk.csv --summary

# Just the last two weeks of TLDR Tech
python3 tldr_agents/agent2_inventory_miner/inventory_miner.py \
  --newsletter tech --start 2026-11-24 --end 2026-12-05 \
  --out outputs/tech_recent.csv
```

**Output columns:** `date, weekday, newsletter, template, sponsor, slot, headline, url`.

**What the summary shows:** issue count, ad impressions, sponsor share (e.g. "AWS: 10 impressions, 75%"), and slot mix.

**Good to know:**
- Issues publish on weekdays only; weekend dates are skipped automatically.
- Pages are cached locally (`cache/pages/`), so re-runs don't re-fetch.
- The `--sleep 0.4` default keeps request rate polite. Raise it if you like.
- Sponsor names are taken from the ad link's domain (best-effort brand map) or the utm_campaign slug. Unresolved names stay as the raw slug: never guessed.

**Real run:** 29 issues of TLDR AI (Oct 27 - Dec 4, 2026) produced 95 ad impressions across 20+ sponsors.

### Agent 3: TLDR Ad Copy Pre-Flight

Validate a draft ad against the conventions visible in real TLDR sponsor ads: length limits per slot, house style (no em dashes, sentence case), banned hype words, and unverified percent claims.

```bash
python3 tldr_agents/agent3_copy_preflight/copy_preflight.py \
  --headline "Where AI policy meets runtime" \
  --body "Half of companies with AI policies never check agent access in real time. Delinea shows how runtime authorization decides each action before it runs." \
  --cta "Read more here" \
  --sponsor "Delinea" --slot primary
```

**Checks included:**

| Check | Blocks? | Why |
|---|---|---|
| Headline length (≤60 primary) | yes | real TLDR ads run 25-60 chars |
| Body length (≤200 primary) | yes | real TLDR ads run 120-200 chars |
| CTA present, ≤30 chars | yes | "Read more here" is the house pattern |
| No em dashes | yes | TLDR house style avoids them |
| Hype words (revolutionary, seamless, ...) | warn | reads like a press release, not a TLDR ad |
| Unverified percent claims | warn | "340% more pipeline" needs a baseline |
| Title Case detection | warn | TLDR headlines use sentence case |
| Sponsor named in copy | warn | TLDR ads name the sponsor in the text |

Exit code 0 = clean, 1 = blocking issues. `--json` for CI or piping.

## Tech stack

Deliberately boring:

- **Python 3.9+** (tested on 3.11)
- **Standard library only**: `urllib`, `re`, `html`, `csv`, `json`, `argparse`, `dataclasses`, `pathlib`
- **No pip installs, no API keys, no accounts, no databases**

Optional, for running the test suite:

- `pytest` (any recent version)

## Quickstart

```bash
git clone https://github.com/huylensl/tldr-demand-gen-agents.git
cd tldr-demand-gen-agents

# Agent 1: score a product
python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --url "https://your-product.com"

# Agent 2: mine a month of sponsors
python3 tldr_agents/agent2_inventory_miner/inventory_miner.py \
  --newsletter ai --start 2026-11-01 --end 2026-12-04 --out outputs/ai.csv --summary

# Agent 3: pre-flight your draft ad
python3 tldr_agents/agent3_copy_preflight/copy_preflight.py \
  --headline "..." --body "..." --cta "..." --sponsor "YourCo"
```

Run the tests:

```bash
pytest tests/
# or: python3 -m pytest tests/
```

## Repository layout

```
tldr-demand-gen-agents/
├── README.md                     ← you are here
├── tldr_agents/
│   ├── common/
│   │   ├── fetch.py              # polite page fetcher + cache
│   │   └── tldr_page.py          # parsers for both TLDR page templates
│   ├── agent1_sponsor_fit/
│   │   └── sponsor_fit.py        # newsletter fit scorer
│   ├── agent2_inventory_miner/
│   │   └── inventory_miner.py    # archive crawler + CSV/summary
│   └── agent3_copy_preflight/
│       └── copy_preflight.py     # ad copy validator
├── fixtures/                     # real TLDR pages, used by tests
│   ├── homepage_tldr.html        # modern template (current issue)
│   ├── issue_tech_2025-12-01.html
│   └── issue_tech_2026-12-01.html
├── tests/                        # 15 tests, all passing
├── outputs/                      # CSVs land here (gitignored)
└── cache/                        # fetched pages (gitignored)
```

## Data sources & etiquette

Everything is public and deliberately so:

- `tldr.tech/{newsletter}/{date}` archive pages (linked from each newsletter's `/archives`)
- `tldr.tech` homepage (renders the current issue)
- The vendor's own public product page (Agent 1 input)
- `tldr.tech/robots.txt` allows these paths; nothing is fetched that robots disallows
- Polite rate: one request per issue, 0.4s sleep between fetches, local cache

No logins, no personal data, no tracking pixels, nothing behind a paywall.

## Limitations (said plainly)

- **Fit scores are heuristics.** They're transparent and auditable, not ML. Treat them as a strong prior, not gospel; confirm with TLDR's media kit.
- **Legacy-template sponsor names come from link domains**, which occasionally resolves to a marketing-host domain (e.g. `aboutamazon.com` for AWS). The headline is always preserved so a human can tell.
- **Slot detection is best-effort in the legacy template** (TLDR changes utm conventions per campaign). The modern homepage template reports slots reliably.
- **No CPMs, pricing, or private audience data.** That belongs to TLDR's sales team, and the repo doesn't try to reverse-engineer it.

## License

MIT. Copy anything, credit optional.

---

*Built as a public work sample: demand gen at Telnyx (238 campaigns, ~$1.25M annual paid spend, pipeline attribution from ad click to Salesforce opportunity). The opinions and code here are personal.*
