# TLDR Demand Gen Agents

Four working agents for TLDR's demand-gen motion: filling the advertiser pipeline, running vertical plays, and keeping sponsors successful. They run on public data only, need no API keys, and take about five minutes to set up.

Built by Hugh Le, who runs demand generation (paid media, ABM, pipeline attribution) at Telnyx. Built as the working sample behind a Senior Demand Generation Manager application at TLDR: the job is to grow marketing-sourced pipeline, open new channels and audiences, and work with Sales on a vertical go-to-market. This repo shows the job being done, not just talked about.

## Who this is for, and the pain it solves

TLDR's demand engine has two sides: **advertisers who buy** and **readers who open**. The revenue comes from sponsors; the pipeline that pays the bills starts with a company saying "we should run a TLDR campaign." Every tool here maps to a moment in that journey:

| You are... | The pain | The agent for it |
|---|---|---|
| A company eyeing TLDR | "Which newsletter? Too many choices, no time to learn them all." | **1. Sponsor-Fit Matcher** |
| Sales or marketing wanting to know who else buys | "Who's advertising in there right now? How crowded is it?" | **2. Inventory & Cadence Miner** |
| Marketing writing ad copy | "Is this ad actually shaped for a newsletter? TLDR has a house style." | **3. Ad Copy Pre-Flight** |
| A demand-gen manager running vertical GTM with Sales | "Which verticals, which accounts, what sequence, and what do Sales say on the call?" | **4. Vertical ABM Playbook** |

Each section below follows the same shape: **Pain point → Why build this → How to use this.**

## Agent 1: Sponsor-Fit Matcher

**Pain point.** TLDR has 14 newsletters. A marketing team buying their first placement doesn't know whether their buyer reads TLDR AI (1.1M, 44% open), TLDR InfoSec, or TLDR Tech. Guessing means money misspent and one bad first campaign.

**Why build this.** The fastest way to turn a curious visitor into a pipeline conversation is to answer "where do I belong?" in seconds, for free. TLDR already ships an Ad Builder that drafts ads; this answers the upstream question the builder assumes is solved. Fewer wrong-fit leads for TLDR's sales team, faster self-serve wins for advertisers.

**How to use this.**

```bash
# From a public product page
python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --url "https://www.delinea.com/products/delinea-platform"

# Or paste marketing text
echo "Developer-first observability for Kubernetes teams" | \
  python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --text - --label "Acme"

# Machine-readable output
python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --url "https://example.com" --json
```

**What comes out.** A ranked list across all 14 newsletters with a score, matched keywords, and reasons: "Information Security: STRONG (identity, compliance, SOC 2 hits). AI: STRONG (AI, agent hits). Marketing: WEAK." Verdicts are STRONG / GOOD / WEAK / NO FIT.

**Honest limitation.** Scores are transparent keyword heuristics, not ML. Every match ships its reasons so a human can audit it. Confirm the final pick with [TLDR's media kit](https://kit.tldr.tech).

**Proof it works.** Delinea, a live TLDR sponsor, scores #1 Information Security and #2 AI: exactly where their ads run today.

## Agent 2: Inventory & Cadence Miner

**Pain point.** Before spending, sponsors ask: "Who else is in this newsletter? How often? Is it crowded?" TLDR's sales team answers this ad hoc, issue by issue, from memory.

**Why build this.** Every TLDR issue's ads are public and archived. Mining them turns a sales question into a spreadsheet: sponsor, slot, date, frequency, share of voice. It arms sales calls with receipts ("AWS ran 3 of the last 4 issues") and helps prospects see the audience they're joining. It is also the data feed for Agent 4.

**How to use this.**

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

**What comes out.** A CSV (`date, weekday, newsletter, template, sponsor, slot, headline, url`) plus a summary: issue count, ad impressions, sponsor share ("AWS: 10 impressions, 75%"), slot mix.

**Honest limitations.** Issues publish on weekdays; weekends are skipped automatically. Sponsor names come from the ad link's domain (best-effort brand map) or the utm slug, and unresolved names stay as the raw slug rather than being guessed.

**Proof it works.** 29 issues of TLDR AI (Oct 27 - Dec 4, 2026) produced 95 ad impressions across 20+ sponsors, names real: AWS, Wispr Flow, Domo, Neo4j, Wiz, Buildkite.

## Agent 3: TLDR Ad Copy Pre-Flight

**Pain point.** A TLDR ad has a house shape: ≤100 words for Primary (3 CTAs), ≤50 Secondary (2 CTAs), ≤30 Quick Links (1 CTA), sentence case, no em dashes, proof over hype. Most first drafts from B2B marketing teams miss these conventions, and weak drafts depress results for both the sponsor and TLDR's sell-through.

**Why build this.** TLDR published its own [best-practices guide](https://advertise.tldr.tech/newsletter-advertising-best-practices/) (limits, style, top-vs-bottom-25% patterns). This agent encodes that guide into a mechanical check that runs in one second, before anyone hits send. Better ads lift the sponsor's numbers and TLDR's renewal rates: the same outcome TLDR's team trains for.

**How to use this.**

```bash
python3 tldr_agents/agent3_copy_preflight/copy_preflight.py \
  --headline "Where AI policy meets runtime" \
  --body "Half of companies with AI policies never check agent access in real time. Delinea shows how runtime authorization decides each action before it runs." \
  --cta "Read more here" --sponsor "Delinea" --slot primary
```

**What comes out.** A pass/fail report: 8 checks (headline and body length per slot, CTA present and short, no em dashes, no hype words, percent claims need a baseline, sentence case, sponsor named in copy). Blocking issues fail the run; soft flags are judgment calls. `--json` for piping.

## Agent 4: Vertical ABM Playbook

**Pain point.** TLDR is moving to a vertical go-to-market: campaign strategy per vertical, with Sales seeing marketing as a partner on every vertical and key account. Today that lives in decks and Slack threads.

**Why build this.** A vertical motion needs repeatable inputs: which newsletters map to the vertical, what 5-week placement sequence to run, which accounts to approach, and what Sales say when they call. This agent produces exactly that one-pager from public data, so the motion survives contact with the calendar. It also directly reuses Agent 2's archive mining, which is the "marketing fuels outbound" idea from the role: public ad-spend signals become an account list.

**How to use this.**

```bash
# Build a playbook for a vertical, seeded with sponsors Agent 2 found
python3 tldr_agents/agent4_vertical_abm/vertical_abm.py \
  --vertical "cybersecurity AI policy enforcement platform" \
  --sponsors-csv outputs/ai_6wk.csv --top-accounts 5

# JSON for downstream tools (Salesforce import, HubSpot list, CRM)
python3 tldr_agents/agent4_vertical_abm/vertical_abm.py --vertical "fintech" --json
```

**What comes out.** A one-page playbook: newsletter fit for the vertical, a five-week placement sequence (TLDR's published pipeline playbook pattern), an account list from real sponsor history, and Sales handoff lines ("AWS: 10 TLDR ads, most recent Dec 4. Open with what changed in cybersecurity this quarter").

**Honest limitations.** The vertical map (which newsletters belong to which vertical) is editorial, documented in the code, and easy to edit. Account scoring is frequency + recency from public ads: a good "why now" list, not a fit-model ranking.

## How the agents work together

```
Agent 2 (mine archives)  ──▶  sponsors.csv  ──▶  Agent 4 (vertical playbook: accounts + handoff lines)
Agent 1 (score fit)      ──▶  ranked newsletters ──▶ Agent 4 (newsletter map per vertical)
Agent 3 (pre-flight)     ──▶  clean draft ad  ──▶  runs in Agent 4's Week 1 slot
```

In one line: **Agent 2 finds the accounts, Agent 1 picks the battlefield, Agent 4 writes the battle plan, Agent 3 makes sure the creative won't embarrass you.**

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

# 1. Score a product against the 14 newsletters
python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --url "https://your-product.com"

# 2. Mine a month of sponsor activity
python3 tldr_agents/agent2_inventory_miner/inventory_miner.py \
  --newsletter ai --start 2026-11-01 --end 2026-12-04 --out outputs/ai.csv --summary

# 3. Pre-flight your ad draft
python3 tldr_agents/agent3_copy_preflight/copy_preflight.py \
  --headline "..." --body "..." --cta "..." --sponsor "YourCo"

# 4. Build a vertical playbook, seeded from step 2's CSV
python3 tldr_agents/agent4_vertical_abm/vertical_abm.py \
  --vertical "your vertical here" --sponsors-csv outputs/ai.csv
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
│   ├── agent3_copy_preflight/
│   │   └── copy_preflight.py     # ad copy validator
│   └── agent4_vertical_abm/
│       └── vertical_abm.py       # vertical playbook + sales handoff
├── fixtures/                     # real TLDR pages, used by tests
│   ├── homepage_tldr.html        # modern template (current issue)
│   ├── issue_tech_2025-12-01.html
│   └── issue_tech_2026-12-01.html
├── tests/                        # 23 tests, all passing
├── outputs/                      # CSVs land here (gitignored)
└── cache/                        # fetched pages (gitignored)
```

## Where the TLDR facts in this repo come from

Every TLDR-specific number and convention here is from TLDR's own public pages, no private data:

- Newsletter lineup, sizes, and open rates: [tldr.tech/signup](https://tldr.tech/signup) FAQ and [kit.tldr.tech](https://kit.tldr.tech)
- Placement specs (Primary 100 words / 3 CTAs, Secondary 50 / 2, Quick Links 30 / 1): [advertising best practices](https://advertise.tldr.tech/newsletter-advertising-best-practices/)
- Campaign-goal taxonomy (brand awareness, lead gen, events/webinars, pipeline/revenue): [advertise.tldr.tech](https://advertise.tldr.tech/) navigation
- Top-25%-vs-bottom-25% patterns and the 5-week sequence: [pipeline and revenue guide](https://advertise.tldr.tech/best-practices/pipeline-and-revenue/)
- Sponsor inventory: parsed from public issue archives (Agent 2)

## Data sources & etiquette

Everything is public:

- `tldr.tech/{newsletter}/{date}` archive pages (linked from each newsletter's `/archives`)
- `tldr.tech` homepage (renders the current issue)
- The vendor's own public product page (Agent 1 input)
- `tldr.tech/robots.txt` allows these paths; nothing is fetched that robots disallows
- Polite rate: one request per issue, 0.4s sleep between fetches, local cache

No logins, no personal data, no tracking pixels, nothing behind a paywall.

## Limitations (said plainly)

- **Fit scores are heuristics.** Transparent and auditable, not ML. Treat them as a strong prior, not gospel.
- **Legacy-template sponsor names come from link domains**, which occasionally resolves to a marketing-host domain (e.g. `aboutamazon.com` for AWS). The headline is always preserved so a human can tell.
- **Slot detection is best-effort in the legacy template** (TLDR changes utm conventions per campaign). The modern homepage template reports slots reliably.
- **No CPMs, pricing, or private audience data.** That belongs to TLDR's sales team, and the repo doesn't try to reverse-engineer it.
- **The 5-week sequence and placement specs are TLDR's published guidance**, encoded as data, not advice invented by this repo.

## License

MIT. Copy anything, credit optional.

---

*Built as a public work sample: demand gen at Telnyx (238 campaigns, ~$1.25M annual paid spend, pipeline attribution from ad click to Salesforce opportunity). The opinions and code here are personal.*
