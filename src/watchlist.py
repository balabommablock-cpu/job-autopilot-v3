"""
Dream company watchlist + career page monitor.
Checks career pages of top AI companies for PM/GTM roles daily.
Saves new roles to manual_apply.json for action.
"""

import json
import logging
import os
import re
from datetime import datetime

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
WATCHLIST_PATH = os.path.join(DATA_DIR, "watchlist.json")
WATCHLIST_HITS_PATH = os.path.join(DATA_DIR, "watchlist_hits.json")

# ══════════════════════════════════════════════════════════════════════════
# DREAM COMPANIES — ordered by Anthropic-trajectory value
# ══════════════════════════════════════════════════════════════════════════

DREAM_COMPANIES = [
    # Tier 1: Frontier AI labs (score 10)
    {
        "company": "Anthropic",
        "careers_url": "https://www.anthropic.com/careers",
        "tier": 1,
        "trajectory_score": 10,
        "notes": "North star. Monitor obsessively.",
    },
    {
        "company": "OpenAI",
        "careers_url": "https://openai.com/careers/search",
        "tier": 1,
        "trajectory_score": 10,
        "notes": "Frontier lab. Strong PM org.",
    },
    {
        "company": "Google DeepMind",
        "careers_url": "https://deepmind.google/about/careers/",
        "tier": 1,
        "trajectory_score": 10,
        "notes": "Research-heavy but has PM roles.",
    },
    {
        "company": "Cohere",
        "careers_url": "https://cohere.com/careers",
        "tier": 1,
        "trajectory_score": 10,
        "notes": "Enterprise AI. Strong PM culture.",
    },
    {
        "company": "Mistral AI",
        "careers_url": "https://mistral.ai/careers",
        "tier": 1,
        "trajectory_score": 10,
        "notes": "Fast-growing European frontier lab.",
    },
    # Tier 2: AI-native companies (score 8-9)
    {
        "company": "Vercel",
        "careers_url": "https://vercel.com/careers",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "AI SDK, v0. Dev tools + AI.",
    },
    {
        "company": "Replit",
        "careers_url": "https://replit.com/site/careers",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "AI-native dev platform.",
    },
    {
        "company": "Cursor",
        "careers_url": "https://www.cursor.com/careers",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "AI code editor. Direct competitor signal.",
    },
    {
        "company": "Perplexity",
        "careers_url": "https://www.perplexity.ai/hub/careers",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "AI search. High growth.",
    },
    {
        "company": "Hugging Face",
        "careers_url": "https://huggingface.co/jobs",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "Open-source AI hub.",
    },
    {
        "company": "Databricks",
        "careers_url": "https://www.databricks.com/company/careers",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "Data + AI platform. Mosaic ML.",
    },
    {
        "company": "Scale AI",
        "careers_url": "https://scale.com/careers",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "AI data infrastructure.",
    },
    {
        "company": "Weights & Biases",
        "careers_url": "https://wandb.ai/site/careers",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "ML ops platform.",
    },
    {
        "company": "LangChain",
        "careers_url": "https://www.langchain.com/careers",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "LLM framework. LangSmith.",
    },
    {
        "company": "Pinecone",
        "careers_url": "https://www.pinecone.io/careers/",
        "tier": 2,
        "trajectory_score": 9,
        "notes": "Vector database for AI.",
    },
    {
        "company": "Anyscale",
        "careers_url": "https://www.anyscale.com/careers",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "Ray. AI infrastructure.",
    },
    {
        "company": "Modal",
        "careers_url": "https://modal.com/careers",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "Cloud for AI/ML.",
    },
    {
        "company": "Replicate",
        "careers_url": "https://replicate.com/about",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "Run ML models via API.",
    },
    {
        "company": "Together AI",
        "careers_url": "https://www.together.ai/careers",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "Open-source AI cloud.",
    },
    {
        "company": "Stability AI",
        "careers_url": "https://stability.ai/careers",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "Open-source generative AI.",
    },
    # Tier 2.5: AI-first application companies
    {
        "company": "Notion",
        "careers_url": "https://www.notion.so/careers",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "AI-powered workspace. Strong PM culture.",
    },
    {
        "company": "Figma",
        "careers_url": "https://www.figma.com/careers/",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "Design + AI features.",
    },
    {
        "company": "Stripe",
        "careers_url": "https://stripe.com/jobs/search",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "Fintech + AI. Strong PM org.",
    },
    {
        "company": "Ramp",
        "careers_url": "https://ramp.com/careers",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "AI-first fintech. Fast growing.",
    },
    {
        "company": "Brex",
        "careers_url": "https://www.brex.com/careers",
        "tier": 2,
        "trajectory_score": 8,
        "notes": "AI-powered spend management.",
    },
]

# PM role patterns to look for on career pages
PM_ROLE_PATTERNS = [
    r"product\s*manager",
    r"senior\s*product\s*manager",
    r"staff\s*product\s*manager",
    r"group\s*product\s*manager",
    r"principal\s*product\s*manager",
    r"head\s*of\s*product",
    r"vp\s*(?:of\s*)?product",
    r"director\s*(?:of\s*)?product",
    r"product\s*lead",
    r"technical\s*product\s*manager",
    r"ai\s*product\s*manager",
    r"gtm\s*(?:lead|manager|director)",
    r"go[\s-]*to[\s-]*market",
    r"product\s*marketing",
]


def init_watchlist():
    """Initialize watchlist.json with dream companies."""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(WATCHLIST_PATH, "w") as f:
        json.dump(DREAM_COMPANIES, f, indent=2)
    logger.info(f"Watchlist initialized with {len(DREAM_COMPANIES)} companies")
    return WATCHLIST_PATH


def load_watchlist() -> list[dict]:
    """Load the watchlist. Initialize if not exists."""
    if not os.path.exists(WATCHLIST_PATH):
        init_watchlist()
    with open(WATCHLIST_PATH) as f:
        return json.load(f)


def load_watchlist_hits() -> list[dict]:
    """Load previously found roles."""
    if os.path.exists(WATCHLIST_HITS_PATH):
        with open(WATCHLIST_HITS_PATH) as f:
            return json.load(f)
    return []


def save_watchlist_hit(hit: dict):
    """Save a new career page hit."""
    hits = load_watchlist_hits()
    # Dedup by company + role
    existing_keys = {(h["company"], h["role"]) for h in hits}
    key = (hit["company"], hit["role"])
    if key not in existing_keys:
        hits.append(hit)
        with open(WATCHLIST_HITS_PATH, "w") as f:
            json.dump(hits, f, indent=2)
        return True
    return False


def extract_pm_roles_from_text(text: str, company: str) -> list[dict]:
    """Extract PM/GTM role mentions from career page text."""
    roles = []
    text_lower = text.lower()
    seen_roles = set()

    for pattern in PM_ROLE_PATTERNS:
        for match in re.finditer(pattern, text_lower):
            start = max(0, match.start() - 20)
            end = min(len(text), match.end() + 80)
            context = text[start:end].strip()
            # Clean up the role title
            role_title = text[match.start():match.end() + 50].split("\n")[0].split(",")[0].split("|")[0].strip()[:80]

            if role_title.lower() not in seen_roles:
                seen_roles.add(role_title.lower())
                roles.append({
                    "company": company,
                    "role": role_title,
                    "context": context,
                    "found_at": datetime.now().isoformat(),
                })

    return roles


def check_career_page(company_entry: dict, page_text: str) -> list[dict]:
    """
    Check a career page's text content for PM roles.
    Returns list of new hits.
    """
    company = company_entry["company"]
    roles = extract_pm_roles_from_text(page_text, company)

    new_hits = []
    for role in roles:
        role["careers_url"] = company_entry["careers_url"]
        role["tier"] = company_entry["tier"]
        role["trajectory_score"] = company_entry["trajectory_score"]
        if save_watchlist_hit(role):
            new_hits.append(role)

    return new_hits


def get_watchlist_summary() -> str:
    """Get a summary of watchlist status."""
    companies = load_watchlist()
    hits = load_watchlist_hits()

    tier_1 = [c for c in companies if c["tier"] == 1]
    tier_2 = [c for c in companies if c["tier"] == 2]

    lines = [
        f"Dream Company Watchlist: {len(companies)} companies",
        f"  Tier 1 (frontier labs): {len(tier_1)}",
        f"  Tier 2 (AI-native): {len(tier_2)}",
        f"  PM roles found: {len(hits)}",
    ]

    if hits:
        lines.append("\nRecent PM role sightings:")
        for h in sorted(hits, key=lambda x: x.get("found_at", ""), reverse=True)[:10]:
            lines.append(f"  [{h.get('tier', '?')}] {h['company']:20s} | {h['role']}")

    return "\n".join(lines)
