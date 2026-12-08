# TLDR Demand Gen Agents

Four working agents for TLDR's demand-gen motion: filling the advertiser pipeline, mining sponsor inventory, pre-flighting ad copy, and running account-based marketing with the touch channels the role owns. All run on public data, need no API keys, and take about five minutes to set up.

Built by Hugh Le, who runs demand generation (paid media, ABM, pipeline attribution) at Telnyx. Built as the working sample behind a Senior Demand Generation Manager application at TLDR: grow marketing-sourced pipeline, open new channels and audiences, and work with Sales on a vertical go-to-market.

## Who each agent is for, and the pain it solves

| # | Agent | Built for | The pain it solves | JD line it maps to |
|---|---|---|---|---|
| 1 | Sponsor-Fit Matcher | TLDR demand-gen team + advertiser prospects | Advertisers can't tell which of 14 newsletters reaches their buyer; every wrong guess is a lost first campaign and a churned sponsor. | "Own paid... and conversion across the funnel" |
| 2 | Inventory & Cadence Miner | TLDR demand-gen team (and Sales) | Nobody can answer "who advertises in this newsletter, how often, how crowded?" without hours of clicking through archives. | "Turn our v1 programs into a machine... reporting on what's working and why" |
| 3 | Ad Copy Pre-Flight | Advertiser prospects + TLDR marketing | Drafts arrive too long, too hyped, and out of house style, which depresses results for the sponsor and TLDR's renewals. | "Testing, optimizing, and reporting on what's working" |
| 4 | ABM Engine (identify → score → tier → orchestrate) | TLDR demand-gen + Sales | The JD's core ask: marketing-sourced pipeline. Today TLDR can't answer "which accounts do we touch, through which channel, this week?" without manual research. | "Own the inbound and marketing-sourced pipeline goals"; "Sit with Sales on accounts and verticals" |

## The four agents, in plain words

### Agent 1: Sponsor-Fit Matcher

**Pain point (from the JD).** The JD owns "paid" and "conversion across the funnel." A prospect landing on TLDR's advertise page with a product nobody can place wastes sales time. Answer "where do you belong?" instantly and the demand engine converts more of its existing traffic: same traffic, more pipeline.

**Why build this.** Every self-serve funnel stalls at the question the user can't answer. TLDR already builds ad copy for sponsors; this answers the upstream question that copy assumes. Better-fit leads reach Sales pre-qualified.

**How to use this (step by step).**

1. Open your terminal.
2. Copy this line and change the web address at the end to any product page:
   `python3 tldr_agents/agent1_sponsor_fit/sponsor_fit.py --url "https://www.delinea.com/products/delinea-platform"`
3. Press Enter.
4. Read the ranking: newsletters ranked best-fit first, each with reasons.

That's it: paste one line, read the answer. Optional: `--text -` to paste text instead of a URL; `--json` for spreadsheets.

**Proof it works.** Delinea (a live TLDR sponsor) scores #1 Information Security and #2 AI: exactly where their ads run today.

### Agent 2: Inventory & Cadence Miner

**Pain point (from the JD).** The JD wants the team to know what's working and why, and to grow "more channels, more audiences." Sponsor inventory is the raw material: who buys, where, how often. It's scattered across daily archive pages.

**Why build this.** This is the dataset that powers everything else: demand sensing for Sales (Agent 4), channel-mix evidence for the demand plan, and a live answer to "is our inventory selling out?" It converts hours of clicking into one command.

**How to use this (step by step).**

1. Open your terminal.
2. Copy this line (it looks at six weeks of TLDR AI issues):
   `python3 tldr_agents/agent2_inventory_miner/inventory_miner.py --newsletter ai --start 2026-10-27 --end 2026-12-04 --out outputs/ai_6wk.csv --summary`
3. Change the newsletter name (`ai` to `tech`, `dev`, `infosec`...) and the dates if you like.
4. Press Enter and wait a moment.
5. Open the CSV it creates (`outputs/ai_6wk.csv`) in any spreadsheet tool.

You get every ad seen in that window: sponsor, slot, date, headline, plus a summary of who leads share of voice.

**Proof it works.** 29 issues of TLDR AI mined: 95 ad impressions, 20+ real sponsors (AWS, Wispr Flow, Domo, Neo4j, Wiz, Buildkite).

### Agent 3: TLDR Ad Copy Pre-Flight

**Pain point (from the JD).** The JD wants HubSpot nurtures and the email calendar owned end to end, and "conversion across the funnel." Ads are top of that funnel. TLDR's own guide (public) names what top-performing ads do: specific numbers, no questions, tight CTAs, sentence case, correct slot lengths.

**Why build this.** Encoding TLDR's published playbook into a one-second check means every draft (internal or from a sponsor) meets the bar before it goes out. Same spend, higher click-through: exactly the lever the JD asks you to pull. The checks were read from TLDR's own pages: Primary 100 words/3 CTAs, Secondary 50/2, Quick Links 30/1.

**How to use this (step by step).**

1. Write your ad idea in three parts: a headline, a short paragraph, a call to action.
2. Open your terminal.
3. Copy this line and fill the three pieces between the quotes:
   `python3 tldr_agents/agent3_copy_preflight/copy_preflight.py --headline "Your headline here" --body "One tight paragraph, under 200 characters." --cta "Read more here" --sponsor "YourBrand" --slot primary`
4. Press Enter.
5. Fix anything marked FAIL (length, em dashes, hype words, unverified claims) and run again until clean.

Exit code 0 = ready. `--json` if you want to wire it into other tools.

### Agent 4: ABM Engine (identify → score → tier → orchestrate)

**Pain point (from the JD).** This is the JD. "Own the inbound and marketing-sourced pipeline goals"; "think in accounts and verticals"; "find creative ways for marketing to fuel outbound." TLDR is moving to vertical GTM, and the DG manager owns turning that into pipeline: which accounts, how scored, which touch channel, in what order.

**Why build this.** An account list without a score is a spreadsheet; a score without a touch plan is a theory. This agent does the full loop: it identifies accounts from TLDR's public sponsor history (companies already spending on newsletter ads: in-market, budget-alive), scores them on intent + fit, tiers them A/B/C, and assigns each tier a multi-channel touch plan across the channels the role owns: dynamic newsletter ads, HubSpot email nurtures, direct mail, field events, and the Sales handoff. It's the ABM motion as a runnable artifact.

**How to use this (step by step).**

1. First run Agent 2 (Inventory Miner) once to get a sponsors CSV. No CSV yet? Skip to step 3 and use seeds only.
2. Open your terminal.
3. Copy this line, then edit two things:
   - the `--vertical` value: the industry you're targeting (like `cybersecurity` or `fintech`)
   - the `--sponsors-csv` path: point it at the file from step 1 (like `outputs/ai_6wk.csv`)

   `python3 tldr_agents/agent4_vertical_abm/vertical_abm.py --sponsors-csv outputs/ai_6wk.csv --vertical cybersecurity --top 6`
4. Press Enter.
5. Read the output: Tier A accounts first (hottest intent), each with a next best action and a why-now line for Sales.
6. Open `outputs/abm_accounts.csv` for the full scored list you can sort and share.

Every account gets:
- a score from 0 to 100 (recency + frequency + breadth of TLDR ad activity, plus vertical fit),
- a tier (A / B / C),
- a touch plan by channel: dynamic newsletter ads, email nurtures, direct mail, field events, sales handoff,
- timing: which week each touch runs.

**Touch plans per tier (assigned to humans, not auto-sent):**

| Tier | Who | Channels and sequence |
|---|---|---|
| A | Highest intent + fit | Dynamic Primary newsletter ad (wks 1-2) → 3-email HubSpot nurture (wks 1-3) → direct mail (wk 3) → field event invite (wk 4) → Sales call (from wk 2) |
| B | Engaged but smaller | Dynamic Secondary ad (wks 1-2) → 2-email nurture (wks 1 and 3) → webinar invite (wk 4) → SDR touch (wk 3) |
| C | Long-shot | Quick Links slot → single value email → re-engage on next signal |

**Scoring, plainly:** recency (35 points max: ran an ad this week beats two months ago), frequency (40 max: 10+ impressions tops out), breadth (15 max: ads across 3 newsletters beats 1), fit (10 max: account name or page matches the vertical). Tier A = 70+, B = 45+, C = below.

**Proof it works.** Fed 6 weeks of TLDR AI sponsor data with `--vertical cybersecurity`: AWS came out Tier A (10 ads, most recent Dec 4, intent 75/75), 8 accounts Tier B, 43 Tier C, each with next actions and why-now lines.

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

## Quickstart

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

*Built as a public work sample: demand gen at Telnyx (238 campaigns, ~$1.25M annual paid spend, pipeline attribution from ad click to Salesforce opportunity). The opinions and code here are personal.*
