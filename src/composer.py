"""
Email composition module.
Saves targets to JSON for Claude Code to compose (no API key needed).
Claude Code writes email drafts back to the same JSON.
"""

import json
import logging
import os

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
COMPOSE_QUEUE_PATH = os.path.join(BASE_DIR, "data", "compose_queue.json")
COMPOSE_RESULTS_PATH = os.path.join(BASE_DIR, "data", "compose_results.json")


def save_compose_queue(targets: list[dict]) -> str:
    """Save researched targets for Claude Code to compose emails."""
    os.makedirs(os.path.dirname(COMPOSE_QUEUE_PATH), exist_ok=True)

    with open(COMPOSE_QUEUE_PATH, "w") as f:
        json.dump(targets, f, indent=2)

    logger.info(f"Saved {len(targets)} targets to compose queue: {COMPOSE_QUEUE_PATH}")
    return COMPOSE_QUEUE_PATH


def load_compose_results() -> list[dict]:
    """Load Claude Code's composed email drafts."""
    if not os.path.exists(COMPOSE_RESULTS_PATH):
        logger.error(f"Compose results not found at {COMPOSE_RESULTS_PATH}")
        return []

    with open(COMPOSE_RESULTS_PATH) as f:
        results = json.load(f)

    logger.info(f"Loaded {len(results)} composed emails")
    return results
