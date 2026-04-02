"""
Scrapes Twitter and LinkedIn for PM hiring posts using Apify actors.
Keeps going until target_posts_with_email are found.
"""

import logging
import os
import time

import yaml
from apify_client import ApifyClient

from .email_extractor import extract_email
from .excel_tracker import append_to_discovery, count_emails_found
from .guardrails import is_role_qualified, has_manual_apply_signal, save_manual_apply

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))


def _load_config() -> dict:
    with open(os.path.join(BASE_DIR, "config.yaml")) as f:
        return yaml.safe_load(f)


def _get_client() -> ApifyClient:
    token = os.environ.get("APIFY_TOKEN", "")
    if not token:
        raise RuntimeError("APIFY_TOKEN environment variable not set")
    return ApifyClient(token)


def _scrape_twitter(client: ApifyClient, keywords: list[str], max_items: int = 200) -> list[dict]:
    """Run Apify Twitter scraper and return normalized posts."""
    config = _load_config()
    actor_id = config["apify"]["actors"]["twitter"]
    posts = []

    for keyword in keywords:
        logger.info(f"Twitter search: {keyword}")
        try:
            run = client.actor(actor_id).call(
                run_input={
                    "searchTerms": [keyword],
                    "maxItems": max_items,
                    "sort": "Latest",
                },
                timeout_secs=300,
            )
            dataset = client.dataset(run["defaultDatasetId"])
            for item in dataset.iterate_items():
                text = item.get("full_text") or item.get("text") or ""
                email = extract_email(text)
                posts.append({
                    "post_date": item.get("created_at", ""),
                    "source": "twitter",
                    "person_name": item.get("user", {}).get("name", ""),
                    "person_title": item.get("user", {}).get("description", ""),
                    "company": _extract_company_from_bio(
                        item.get("user", {}).get("description", "")
                    ),
                    "role_mentioned": _extract_role(text),
                    "post_url": f'https://twitter.com/{item.get("user", {}).get("screen_name", "")}/status/{item.get("id_str", "")}',
                    "post_text": text,
                    "email": email,
                })
        except Exception as e:
            logger.error(f"Twitter scrape failed for '{keyword}': {e}")
            continue

    return posts


def _scrape_linkedin(client: ApifyClient, keywords: list[str], max_items: int = 200) -> list[dict]:
    """Run Apify LinkedIn post scraper and return normalized posts."""
    config = _load_config()
    actor_id = config["apify"]["actors"]["linkedin_posts"]
    posts = []

    for keyword in keywords:
        logger.info(f"LinkedIn search: {keyword}")
        try:
            run = client.actor(actor_id).call(
                run_input={
                    "searchTerms": [keyword],
                    "maxResults": max_items,
                    "deepScrape": True,
                },
                timeout_secs=300,
            )
            dataset = client.dataset(run["defaultDatasetId"])
            for item in dataset.iterate_items():
                text = item.get("text") or item.get("commentary") or ""
                email = extract_email(text)
                author = item.get("author", {}) or {}
                posts.append({
                    "post_date": item.get("postedDate", ""),
                    "source": "linkedin",
                    "person_name": author.get("name", item.get("authorName", "")),
                    "person_title": author.get("headline", item.get("authorHeadline", "")),
                    "company": author.get("company", item.get("authorCompany", "")),
                    "role_mentioned": _extract_role(text),
                    "post_url": item.get("url", item.get("postUrl", "")),
                    "post_text": text,
                    "email": email,
                })
        except Exception as e:
            logger.error(f"LinkedIn scrape failed for '{keyword}': {e}")
            continue

    return posts


def _extract_company_from_bio(bio: str) -> str:
    """Best-effort company extraction from Twitter bio."""
    markers = [" at ", " @", " | "]
    lower = bio.lower()
    for m in markers:
        if m in lower:
            idx = lower.index(m)
            rest = bio[idx + len(m):].strip()
            return rest.split(",")[0].split("|")[0].split("\n")[0].strip()[:80]
    return ""


def _extract_role(text: str) -> str:
    """Best-effort role extraction from post text. Returns empty string if no role found."""
    # PM roles (what we want)
    pm_keywords = [
        "product manager", "head of product", "vp product", "vp of product",
        "product lead", "senior pm", "group pm", "staff pm", "principal pm",
        "director of product", "chief product", "pm role", "product owner",
        "product strategy", "product operations", "growth pm", "technical pm",
        "gtm lead", "gtm manager", "go-to-market",
    ]
    # Engineering roles (what we want to label correctly so guardrails can reject)
    eng_keywords = [
        "software engineer", "backend engineer", "frontend engineer",
        "fullstack engineer", "full-stack engineer", "data engineer",
        "ml engineer", "ai engineer", "devops engineer", "platform engineer",
        "product engineer", "founding engineer", "staff engineer",
        "senior engineer", "principal engineer", "sre", "developer",
        "engineering manager",
    ]
    lower = text.lower()

    # Check PM keywords first
    for kw in pm_keywords:
        if kw in lower:
            idx = lower.index(kw)
            return text[idx:idx + len(kw) + 30].split("\n")[0].strip()[:100]

    # Check engineering keywords — label them correctly so guardrails can reject
    for kw in eng_keywords:
        if kw in lower:
            idx = lower.index(kw)
            return text[idx:idx + len(kw) + 30].split("\n")[0].strip()[:100]

    # No recognizable role found — return empty, NOT "Product Manager"
    return ""


def scrape_until_target(target_count: int = 100) -> int:
    """
    Keep scraping Twitter + LinkedIn until target_count posts with emails are found.
    Returns total posts with emails found so far.
    """
    config = _load_config()
    client = _get_client()
    all_keywords = config["search"]["keywords"] + config["search"].get("keywords_india", [])
    excluded = [c.lower() for c in config["search"].get("excluded_companies", [])]

    current_count = count_emails_found()
    logger.info(f"Starting scrape. Current email count: {current_count}, target: {target_count}")

    if current_count >= target_count:
        logger.info("Target already met.")
        return current_count

    # Batch keywords into groups for iterative scraping
    batch_size = 5
    for i in range(0, len(all_keywords), batch_size):
        batch = all_keywords[i:i + batch_size]

        # Scrape both platforms
        twitter_posts = _scrape_twitter(client, batch, max_items=100)
        linkedin_posts = _scrape_linkedin(client, batch, max_items=100)
        all_posts = twitter_posts + linkedin_posts

        # Filter excluded companies
        filtered = [
            p for p in all_posts
            if not any(exc in (p.get("company", "") or "").lower() for exc in excluded)
        ]

        # GUARDRAILS: filter to PM/product roles at scrape time
        pre_count = len(filtered)
        pm_posts = []
        non_pm_posts = []
        for p in filtered:
            role_ok, _ = is_role_qualified(p.get("role_mentioned", ""), p.get("post_text", ""))
            if role_ok:
                pm_posts.append(p)
            else:
                non_pm_posts.append(p)

        skipped_roles = len(non_pm_posts)
        if skipped_roles:
            logger.info(f"Guardrails filtered {skipped_roles} non-PM roles at scrape time")

        # Save PM posts without emails to manual_apply repository
        manual_apply_posts = [
            p for p in pm_posts
            if not p.get("email") or has_manual_apply_signal(p.get("post_text", ""))
        ]
        if manual_apply_posts:
            save_manual_apply(manual_apply_posts)
            logger.info(f"Saved {len(manual_apply_posts)} PM posts without email to manual_apply.json")

        filtered = pm_posts

        if filtered:
            added = append_to_discovery(filtered)
            logger.info(f"Added {added} new posts to discovery.xlsx")

        current_count = count_emails_found()
        logger.info(f"Posts with emails: {current_count}/{target_count}")

        if current_count >= target_count:
            logger.info("Target reached!")
            break

        # Rate limit between batches
        time.sleep(5)

    return current_count
