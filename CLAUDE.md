# Job Autopilot v3

## Career North Star: Anthropic
All decisions optimize for Rishabh's path to Anthropic.
BFSI/fintech is background, NOT goal. Prioritize AI-native companies.

## Quick Start
```bash
source venv/bin/activate
python -m src.main status            # See where things stand
python -m src.main watchlist          # Check dream company PM roles
python -m src.main check-replies      # Check for replies (sends iMessage alerts)
```

## Single-Conversation Flow for Claude
When the user says "run the pipeline":
1. **Scrape** HN/Twitter/LinkedIn for PM roles
2. **Guardrails auto-filter** (PM roles only, engineering hard-rejected)
3. **Show user the qualified list** → user approves (MANDATORY, never skip)
4. **Tier the targets** by AI-trajectory score (Tier 1/2/3)
5. **Research + Compose** — launch parallel agents:
   - Tier 1 (score 9-10): deep research, hand-crafted email, specific portfolio link
   - Tier 2 (score 7-8): research + company-specific hooks
   - Tier 3 (score 5-6): auto-composed template (no agent needed)
6. **Generate per-company PDF resume** (never reuse another company's)
7. **Send via SMTP** with PDF attached → log to applied.xlsx
8. **Report** what was sent, tiered breakdown

## Architecture
```
scrape (Apify / HN / YC)
  → guardrails filter (PM/GTM roles only)
    → user approval (MANDATORY)
      → tier assignment (1=deep, 2=strong, 3=template)
        → research (Tier 1: deep, Tier 2: light, Tier 3: none)
          → compose (Tier 1: hand-crafted, Tier 2: hooks, Tier 3: auto)
            → generate resume (reportlab, per-company PDF)
              → send (SMTP + PDF attachment + Message-ID tracking)
                → log to applied.xlsx (single dedup source)
                  → reply monitor (IMAP + iMessage alerts)
```

## Key Files
| File | Purpose |
|------|---------|
| `src/main.py` | Orchestrator — all commands |
| `src/guardrails.py` | Role filter, AI-trajectory scoring, email validation **(MANDATORY)** |
| `src/tiered_composer.py` | Tier 1/2/3 compose prompts + Tier 3 auto-compose |
| `src/watchlist.py` | 25 dream companies (Anthropic → Brex) + career page monitor |
| `src/yc_scraper.py` | YC Work at a Startup PM role scraper |
| `src/reply_monitor.py` | IMAP reply detection + instant iMessage alerts |
| `src/scraper.py` | Apify Twitter + LinkedIn scraping (role-filtered) |
| `src/cv_generator.py` | ATS PDF resume, designation swap, per-company generation |
| `src/sender.py` | SMTP sender: dedup, rate limit, Message-ID, PDF attachment |
| `src/excel_tracker.py` | applied.xlsx, discovery.xlsx, skipped.xlsx |
| `src/digest.py` | iMessage daily stats |
| `src/designation.py` | VP vs Senior PM logic |

## Commands
```bash
python -m src.main scrape            # Scrape Twitter/LinkedIn for PM roles
python -m src.main prepare-research  # Guardrails → research queue
python -m src.main prepare-compose   # Tiered compose queue (Tier 1/2/3)
python -m src.main send              # Send with guardrails + dedup + PDF
python -m src.main check-replies     # IMAP check + iMessage alert on reply
python -m src.main watchlist         # Dream company watchlist status
python -m src.main watchlist-init    # Initialize/reset 25 dream companies
python -m src.main digest            # iMessage daily summary
python -m src.main status            # Full pipeline status
```

## Tiered Outreach System

| Tier | Score | Companies | Effort | Compose Method |
|------|-------|-----------|--------|----------------|
| 1 | 9-10 | Anthropic, OpenAI, Cohere, Cursor, Perplexity | Deep research, hand-crafted, portfolio link | Claude agent with `tier1_compose_queue.json` |
| 2 | 7-8 | Scale AI, Notion, Stripe, Ramp, LangChain | Company-specific hooks from post context | Claude agent with `tier2_compose_queue.json` |
| 3 | 5-6 | Generic PM roles | Auto-composed template | `tiered_composer.compose_tier_3()` — no agent needed |

Tier 1 emails include:
- Deep company research (funding, product, recent news)
- Person-specific context (their background, title)
- Specific portfolio project link relevant to their domain
- Under 150 words, sounds human not template

## Dream Company Watchlist (25 companies)
Tier 1 (frontier labs, score 10): Anthropic, OpenAI, Google DeepMind, Cohere, Mistral AI
Tier 2 (AI-native, score 8-9): Vercel, Replit, Cursor, Perplexity, Hugging Face, Databricks, Scale AI, W&B, LangChain, Pinecone, Anyscale, Modal, Replicate, Together AI, Stability AI, Notion, Figma, Stripe, Ramp, Brex

Claude should check these career pages for PM roles when the user asks.
New roles → saved to `data/watchlist_hits.json` + `data/manual_apply.json`.

## Guardrails — MANDATORY, NO BYPASS

### Role Qualification
ONLY PM/GTM roles pass:
- PM at all levels (Associate → CPO)
- GTM Lead/Manager/Director
- Product Marketing

HARD REJECT:
- Founding Engineer, Product Engineer
- All SWE/Backend/Frontend/Fullstack/ML/AI/Data/DevOps Engineer
- Developers, Designers, Sales, Research
- Any role with "engineer" or "developer" in title

### AI-Trajectory Scoring
- 10: Frontier AI labs
- 8-9: AI-native companies (name has "AI", LLM/agent/model keywords)
- 7: Dev tools, API platforms
- 6: B2B SaaS, data platforms
- 5: Everything else

### Three Output Buckets
1. **qualified** — PM role + email → tiered compose → send
2. **manual_apply** — PM role, no email ("apply on website") → `data/manual_apply.json`
3. **rejected** — wrong role → `skipped.xlsx`

### Enforced At (3 checkpoints)
1. Scrape time → non-PM filtered before saving
2. prepare-research → filtered before research
3. send → final gate before any email leaves

## Dedup
- `applied.xlsx` = SINGLE source of truth
- `sender.py` checks `get_applied_emails()` before every send
- Never sends to same email twice regardless of which script runs

## Resume Rules
- Every email gets a company-specific PDF from `src/cv_generator.py`
- NEVER fall back to another company's resume
- If no match exists, generate fresh on-the-fly
- Designation: leadership keywords → VP of Product, else → Senior Product Manager

## Reply Monitoring
- `src/reply_monitor.py` checks Gmail IMAP for replies from outreach targets
- Matches sender against `applied.xlsx` emails
- Updates status to "replied" in applied.xlsx
- Sends INSTANT iMessage alert with preview
- Run: `python -m src.main check-replies`

## Tracking Files
| File | Purpose |
|------|---------|
| `applied.xlsx` | **THE dedup source**. Every send logged here. |
| `discovery.xlsx` | Raw scraped posts |
| `skipped.xlsx` | Rejected targets |
| `data/manual_apply.json` | PM roles needing manual application |
| `data/watchlist.json` | 25 dream companies |
| `data/watchlist_hits.json` | PM roles found on dream company career pages |
| `data/yc_pm_roles.json` | PM roles from YC Work at a Startup |
| `data/outreach_log.xlsx` | Detailed send report |

## Manual Actions
- **Delete Gmail drafts**: ~102 stale drafts from batch sends. Gmail → Drafts → select all → delete.
- **Manual apply targets**: Check `data/manual_apply.json` for PM roles at career pages.
- **Watchlist career pages**: Claude should check these when asked — fetch career page, extract PM roles.

## Environment Variables
- `GMAIL_APP_PASSWORD` — Gmail App Password for SMTP + IMAP
- `APIFY_TOKEN` — Apify API token
- `ANTHROPIC_API_KEY` — Claude API key (for researcher agents)
- `IMESSAGE_RECIPIENT` — Phone number for iMessage alerts
