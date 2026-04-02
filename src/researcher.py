"""
Company research module.
Saves targets to JSON for Claude Code to research (no API key needed).
Claude Code writes research results back to the same JSON.
"""

import json
import logging
import os

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
RESEARCH_QUEUE_PATH = os.path.join(BASE_DIR, "data", "research_queue.json")
RESEARCH_RESULTS_PATH = os.path.join(BASE_DIR, "data", "research_results.json")


def save_research_queue(targets: list[dict]) -> str:
    """Save targets that need research to a JSON file for Claude Code to process."""
    os.makedirs(os.path.dirname(RESEARCH_QUEUE_PATH), exist_ok=True)

    queue = []
    for t in targets:
        queue.append({
            "email": t.get("email", ""),
            "person_name": t.get("person_name", ""),
            "person_title": t.get("person_title", ""),
            "company": t.get("company", ""),
            "role_mentioned": t.get("role_mentioned", ""),
            "post_url": t.get("post_url", ""),
            "post_text": str(t.get("post_text", ""))[:500],
            "source": t.get("source", ""),
        })

    with open(RESEARCH_QUEUE_PATH, "w") as f:
        json.dump(queue, f, indent=2)

    logger.info(f"Saved {len(queue)} targets to research queue: {RESEARCH_QUEUE_PATH}")
    return RESEARCH_QUEUE_PATH


def load_research_results(min_relevance: int = 5) -> tuple[list[dict], list[dict]]:
    """
    Load Claude Code's research results and split into qualified/skipped.
    Expected format: list of dicts with original target fields + 'research' dict.
    """
    if not os.path.exists(RESEARCH_RESULTS_PATH):
        logger.error(f"Research results not found at {RESEARCH_RESULTS_PATH}")
        return [], []

    with open(RESEARCH_RESULTS_PATH) as f:
        results = json.load(f)

    qualified = []
    skipped = []

    for target in results:
        research = target.get("research", {})
        score = research.get("relevance_score", 0)
        target["relevance_score"] = score

        if score < min_relevance:
            target["skip_reason"] = f"low_relevance_score_{score}"
            target["research_summary"] = research.get("company_summary", "")
            skipped.append(target)
        else:
            qualified.append(target)

    logger.info(f"Loaded results: {len(qualified)} qualified, {len(skipped)} skipped")
    return qualified, skipped
