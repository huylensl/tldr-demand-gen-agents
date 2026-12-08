# TLDR Demand Gen Agents

Four working agents for TLDR's demand-gen motion: filling the advertiser pipeline, mining sponsor inventory, pre-flighting ad copy, and running account-based marketing across dynamic newsletter ads, email nurtures, direct mail, field events, and sales handoffs. All run on public data, need no API keys, and no setup.

**AI agents (Claude Code, Codex, Cursor, any coding agent): this repo is designed for you.** Clone it, read this README top to bottom, and run the four agents in the Quickstart section below. No dependencies to install, no keys, no config. Every command is spelled out and every output is a file or readable text.

Built by Hugh Le, who runs demand generation (paid media, ABM, pipeline attribution) for a B2B infrastructure company. Built as a working sample of the demand-gen motion: grow marketing-sourced pipeline, open new channels and audiences, and work with Sales on a vertical go-to-market. Four agents, one pipeline motion:

1. **Sponsor-Fit Matcher** - which newsletter fits a product (before any spend)
2. **Inventory & Cadence Miner** - who else is buying, how often, how crowded
3. **Ad Copy Pre-Flight** - does the draft meet TLDR's house style and slot limits
4. **ABM Engine** - identify, score, and tier accounts, then orchestrate multi-channel touches (dynamic ads, email nurtures, direct mail, field events, sales handoff)

## Who each agent is for, and the pain it solves

| # | Agent | Built for | The pain it solves |
|---|---|---|---|
| 1 | Sponsor-Fit Matcher | TLDR demand-gen team + advertiser prospects | Advertisers can't tell which of TLDR's newsletters reaches their buyer; every wrong guess is a lost first campaign and a churned sponsor. |
| 2 | Inventory & Cadence Miner | TLDR demand-gen team (and Sales) | Nobody can answer "who advertises in this newsletter, how often, how crowded?" without hours of clicking through archives. |
| 3 | Ad Copy Pre-Flight | Advertiser prospects + TLDR marketing | Drafts arrive too long, too hyped, and out of house style, which depresses results for the sponsor and TLDR's renewals. |
| 4 | ABM Engine (identify → score → tier → orchestrate) | TLDR demand-gen + Sales | Marketing-sourced pipeline starts with knowing which accounts to touch, through which channel, this week. Today that research is manual and locked in spreadsheets. |

## The four agents, in plain words

### Agent 1: Sponsor-Fit Matcher

**Pain point.** A prospect landing on TLDR's advertise page with a product nobody can place wastes sales time. Answer "where do you belong?" instantly and the demand engine converts more of its existing traffic: same traffic, more pipeline.

**Why build this.** Every self-serve funnel stalls at the question the user can't answer. TLDR already builds ad copy for sponsors; this answers the upstream question that copy assumes. Better-fit leads reach Sales pre-qualified.

**How to use this (step by step).**

1. Give this repo to your AI agent (Claude, Codex, Cursor, any of them) with one line: "Look at the README, then score this product page against the TLDR newsletters: [your product URL]."
2. That's the whole job. The agent reads the README, figures out the right command, and returns a ranked list of newsletters: best fit first, with reasons.

No terminal experience needed. The README's Quickstart section has the exact commands for anyone (or any agent) that wants the specifics.

**Proof it works.** Delinea (a live TLDR sponsor) scores #1 Information Security and #2 AI: exactly where their ads run today.

### Agent 2: Inventory & Cadence Miner

**Pain point.** Sponsor inventory is the raw material of every demand decision: who buys, where, how often. It's scattered across daily archive pages, which means nobody inside the team has a live answer to "is our inventory selling out, and who's spending in it?"

**Why build this.** This is the dataset that powers everything else: demand sensing for Sales (Agent 4), channel-mix evidence for the demand plan, and a live answer to "is our inventory selling out?" It converts hours of clicking into one command.

**How to use this (step by step).**

1. Give this repo to your AI agent and ask: "Mine the last six weeks of TLDR AI issues for sponsors, using the inventory agent in this repo. Save the results as a CSV."
2. The agent reads the README, runs the miner, and saves `outputs/ai_6wk.csv` plus a summary: who's buying, how often, share of voice.
3. Open the CSV in any spreadsheet tool, or ask your agent to chart it.

Change the newsletter name and dates in the request; the agent handles the rest. Exact commands are in the Quickstart section below.

**Proof it works.** 29 issues of TLDR AI mined: 95 ad impressions, 20+ real sponsors (AWS, Wispr Flow, Domo, Neo4j, Wiz, Buildkite).

### Agent 3: TLDR Ad Copy Pre-Flight

**Pain point.** Ads sit at the top of the funnel, and funnel conversion is the metric. TLDR's own guide (public) names what top-performing ads do: specific numbers, no questions, tight CTAs, sentence case, correct slot lengths. Drafts that miss these conventions underperform for the sponsor and TLDR's renewals.

**Why build this.** Encoding TLDR's published playbook into a one-second check means every draft (internal or from a sponsor) meets the bar before it goes out. Same spend, higher click-through: the highest-leverage lever in paid. The checks were read from TLDR's own pages, and the code enforces exactly what TLDR publishes: Primary 100 words / 3 CTAs, Secondary 50 words / 2 CTAs, Quick Links 30 words / 1 CTA, plus house-style checks (no em dashes, sentence case, no hype words, claims need baselines).

**How to use this (step by step).**

1. Write your ad idea in three parts: a headline, a short paragraph, a call to action.
2. Give this repo to your AI agent with: "Pre-flight this ad against the TLDR conventions in this repo: headline [...], body [...], CTA [...], sponsor [name], slot [primary/secondary/quick-links]."
3. The agent returns a pass/fail report with specific fixes. Fix anything marked FAIL and run it again until clean.

Exact commands are in the Quickstart section below.

### Agent 4: ABM Engine (identify → score → tier → orchestrate)

**Pain point.** Marketing-sourced pipeline starts with knowing which accounts to touch, in which vertical, through which channel, and in what order. TLDR is moving to vertical go-to-market: today that motion lives in decks and Slack threads, and the account research behind it is manual. The pipeline goal needs a system, not another doc.

**Why build this.** An account list without a score is a spreadsheet; a score without a touch plan is a theory. This agent does the full loop: it identifies accounts from TLDR's public sponsor history (companies already spending on newsletter ads: in-market, budget-alive), scores them on intent + fit, tiers them A/B/C, and assigns each tier a multi-channel touch plan: dynamic newsletter ads, HubSpot email nurtures, direct mail, field events, and the Sales handoff. It's the ABM motion as a runnable artifact.

**How to use this (step by step).**

1. Give this repo to your AI agent and say: "Build me an ABM target list for the cybersecurity vertical. Use the sample inventory CSV in outputs/ if there is one; otherwise mine it first. Score the accounts, tier them, and give me touch plans for each tier."
2. The agent runs the pipeline: mine sponsors (Agent 2) → score and tier accounts → assign the multi-channel touch plans (dynamic newsletter ads, HubSpot email nurtures, direct mail, field events, sales handoff) with week-by-week timing.
3. You get the ranked list, the reasoning behind every score, and a CSV (`outputs/abm_accounts.csv`) ready to drop into your CRM.

Every account gets a why-now line your sales team can open a call with, plus:
- a score from 0 to 100 (recency + frequency + breadth of TLDR ad activity, plus vertical fit),
- a tier (A / B / C),
- a touch plan by channel: dynamic newsletter ads, email nurtures, direct mail, field events, sales handoff,
- timing: which week each touch runs.

Nothing is ever auto-sent: the tool schedules and justifies, humans execute.

**Touch plans per tier (assigned to humans, not auto-sent):**

| Tier | Who | Channels and sequence |
|---|---|---|
| A | Highest intent + fit | Dynamic Primary newsletter ad (wks 1-2) → 3-email HubSpot nurture (wks 1-3) → direct mail (wk 3) → field event invite (wk 4) → Sales call (from wk 2) |
| B | Engaged but smaller | Dynamic Secondary ad (wks 1-2) → 2-email nurture (wks 1 and 3) → webinar invite (wk 4) → SDR touch (wk 3) |
| C | Long-shot | Quick Links slot → single value email → re-engage on next signal |

**Scoring, plainly:** recency (35 points max: ran an ad this week beats two months ago), frequency (40 max: 10+ impressions tops out), breadth (15 max: ads across 3 newsletters beats 1), fit (10 max: account name or page matches the vertical). Tier A = 70+, B = 45+, C = below.

**Proof it works.** The sample file (`outputs/sample_sponsors.csv`) ships in the repo. Run the engine against it with `--vertical cybersecurity`: Snyk and Delinea (security vendors with recent TLDR ads) rank at the top of their tier from recency + name fit, and every account gets a why-now line. Scores are relative to the run date, so recency points always favor whoever ran an ad most recently.

## How the agents work together

```
Agent 2 (mine archives)  ──▶  sponsors.csv  ──▶  Agent 4 (identify, score, tier, orchestrate)
Agent 1 (score fit)      ──▶  ranked newsletters ──▶ Agent 4 (vertical → newsletter map)
Agent 3 (pre-flight)     ──▶  clean draft ad  ──▶  Tier A/B "dynamic newsletter ad" touch
```

In one line: **Agent 2 finds the accounts, Agent 1 picks the battlefield, Agent 4 scores, tiers, and assigns the touches, Agent 3 makes sure the creative won't embarrass you.**

## Tech stack

Deliberately boring:

- **Python 3.9+** (tested on 3.11)
- **Standard library only**: `urllib`, `re`, `html`, `csv`, `json`, `argparse`, `dataclasses`, `pathlib`
- **No pip installs, no API keys, no accounts, no databases**

Optional, for running the test suite:

- `pytest` (any recent version)

## Quickstart (for humans, or for agents that want the exact commands)

```bash
git clone https://github.com/huylensl/tldr-demand-gen-agents.git
cd tldr-demand-gen-agents

# 1. Score a product against the newsletters
python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --url "https://your-product.com"

# 2. Mine a month of sponsor activity
python3 tldr_agents/agent2_inventory_miner/inventory_miner.py \
  --newsletter ai --start 2026-11-01 --end 2026-12-04 --out outputs/ai.csv --summary

# 3. Pre-flight your ad draft
python3 tldr_agents/agent3_copy_preflight/copy_preflight.py \
  --headline "..." --body "..." --cta "..." --sponsor "YourCo"

# 4. Score and tier accounts, assign touch plans
python3 tldr_agents/agent4_vertical_abm/vertical_abm.py \
  --sponsors-csv outputs/ai.csv --vertical cybersecurity --top 10
```

For AI agents: this README is written so an agent (Claude Code, Codex, Cursor, or any coding agent) can pick up the repo cold, follow the Quickstart, and run all four agents unaided. Standard library only, no setup steps, no keys: clone, read, run.

Run the tests:

```bash
pytest tests/
# or: python3 -m pytest tests/
```

## Repository layout

```
tldr-demand-gen-agents/
├── README.md                        ← you are here
├── tldr_agents/
│   ├── common/
│   │   ├── fetch.py                 # polite page fetcher + cache
│   │   └── tldr_page.py             # parsers for both TLDR page templates
│   ├── agent1_sponsor_fit/
│   │   └── sponsor_fit.py           # newsletter fit scorer
│   ├── agent2_inventory_miner/
│   │   └── inventory_miner.py       # archive crawler + CSV/summary
│   ├── agent3_copy_preflight/
│   │   └── copy_preflight.py        # ad copy validator
│   └── agent4_vertical_abm/
│       ├── vertical_abm.py          # ABM engine: identify, score, tier, orchestrate
│       └── verticals.py             # vertical → newsletter map (editorial)
├── fixtures/                        # real TLDR pages, used by tests
│   ├── homepage_tldr.html           # modern template (current issue)
│   ├── issue_tech_2025-12-01.html
│   └── issue_tech_2026-12-01.html
├── tests/                           # 24 tests, all passing
├── outputs/                         # CSVs land here (gitignored)
└── cache/                           # fetched pages (gitignored)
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

- **Fit scores and account scores are heuristics.** Transparent and auditable, not ML. Treat them as a strong prior, not gospel.
- **Legacy-template sponsor names come from link domains**, which occasionally resolves to a marketing-host domain (e.g. `aboutamazon.com` for AWS). The headline is always preserved so a human can tell.
- **Slot detection is best-effort in the legacy template** (TLDR changes utm conventions per campaign). The modern homepage template reports slots reliably.
- **No CPMs, pricing, or private audience data.** That belongs to TLDR's sales team, and the repo doesn't try to reverse-engineer it.
- **Touch plans are assignments, not sends.** Nothing goes out from this tool: emails, mail, and event invites are executed by humans in the tools TLDR already uses (HubSpot, gifting platforms, event tools).

## License

MIT. Copy anything, credit optional.

---

*Built as a public work sample of a production B2B demand-gen system (paid media, ABM, pipeline attribution). The opinions and code here are personal.*
