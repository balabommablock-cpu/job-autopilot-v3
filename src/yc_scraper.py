"""
YC Work at a Startup scraper.
Scrapes PM/GTM roles from YC's job board, filtered by AI companies.
"""

import json
import logging
import os
import re
from datetime import datetime

from .guardrails import is_role_qualified, save_manual_apply, score_anthropic_trajectory

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
YC_RESULTS_PATH = os.path.join(DATA_DIR, "yc_pm_roles.json")

# YC Work at a Startup search URL for product roles
YC_SEARCH_URL = "https://www.workatastartup.com/jobs?role=product"

# AI-signal keywords in company description
AI_COMPANY_SIGNALS = [
    "ai", "artificial intelligence", "machine learning", "ml",
    "llm", "large language model", "generative", "gpt",
    "nlp", "natural language", "deep learning", "neural",
    "foundation model", "transformer", "rlhf",
    "computer vision", "autonomous", "robotics",
    "data platform", "analytics", "intelligence platform",
]


def parse_yc_jobs_from_text(page_text: str) -> list[dict]:
    """
    Parse YC job listings from page text.
    Expected to be called with text from web fetch of YC jobs page.
    """
    jobs = []

    # Look for job-like patterns in the text
    # YC pages typically have: Company Name - Role Title - Location
    lines = page_text.split("\n")

    current_company = ""
    current_description = ""

    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue

        # Try to detect role titles
        role_lower = line.lower()
        is_pm_role = any(
            re.search(pattern, role_lower)
            for pattern in [
                r"product\s*manager",
                r"head\s*of\s*product",
                r"vp\s*(?:of\s*)?product",
                r"director\s*(?:of\s*)?product",
                r"product\s*lead",
                r"gtm",
                r"go[\s-]*to[\s-]*market",
                r"product\s*marketing",
                r"senior\s*pm\b",
                r"group\s*pm\b",
                r"staff\s*pm\b",
            ]
        )

        if is_pm_role:
            # Look backwards for company name
            company = ""
            for j in range(max(0, i - 5), i):
                candidate = lines[j].strip()
                if candidate and len(candidate) < 60 and not any(
                    kw in candidate.lower() for kw in ["remote", "location", "salary", "apply"]
                ):
                    company = candidate
                    break

            # Look forward for description
            desc = ""
            for j in range(i + 1, min(len(lines), i + 10)):
                candidate = lines[j].strip()
                if candidate and len(candidate) > 20:
                    desc += candidate + " "
                if len(desc) > 200:
                    break

            jobs.append({
                "company": company or "Unknown YC Company",
                "role_mentioned": line[:100],
                "post_text": desc.strip()[:500],
                "source": "yc_work_at_startup",
                "found_at": datetime.now().isoformat(),
            })

    return jobs


def filter_yc_jobs(jobs: list[dict]) -> dict:
    """
    Filter YC jobs through guardrails.
    Returns qualified PM roles with AI-trajectory scoring.
    """
    qualified = []
    manual = []

    for job in jobs:
        role = job.get("role_mentioned", "")
        post_text = job.get("post_text", "")
        company = job.get("company", "")

        # Check role qualification
        role_ok, _ = is_role_qualified(role, post_text)
        if not role_ok:
            continue

        # Score trajectory
        job["trajectory_score"] = score_anthropic_trajectory(company, role, post_text)

        # All YC jobs are manual apply (no email, application via website)
        job["manual_reason"] = "YC Work at a Startup — apply via website"
        manual.append(job)

    # Save to manual_apply
    if manual:
        save_manual_apply(manual)

    # Also save to dedicated YC results
    os.makedirs(DATA_DIR, exist_ok=True)
    existing = []
    if os.path.exists(YC_RESULTS_PATH):
        with open(YC_RESULTS_PATH) as f:
            existing = json.load(f)

    existing_keys = {(j["company"], j["role_mentioned"]) for j in existing}
    new = [j for j in manual if (j["company"], j["role_mentioned"]) not in existing_keys]
    if new:
        existing.extend(new)
        with open(YC_RESULTS_PATH, "w") as f:
            json.dump(existing, f, indent=2)

    return {
        "total_found": len(jobs),
        "pm_roles": len(manual),
        "new": len(new),
    }
