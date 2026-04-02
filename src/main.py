"""
Orchestrator for Job Autopilot v3.

Architecture: Python handles scraping, CV gen, Excel, and sending.
Claude Code (in conversation) handles research and email composition.
Tiered outreach: Tier 1 (deep), Tier 2 (strong), Tier 3 (template).

Usage:
  python -m src.main scrape              # Scrape Twitter/LinkedIn for PM roles
  python -m src.main prepare-research    # Save targets needing research to JSON
  python -m src.main prepare-compose     # Build tiered compose queue
  python -m src.main send                # Send composed emails with CV attachments
  python -m src.main check-replies       # Check for replies + send iMessage alerts
  python -m src.main watchlist           # Show dream company watchlist status
  python -m src.main watchlist-init      # Initialize/reset watchlist
  python -m src.main digest              # Send iMessage daily summary
  python -m src.main status              # Full pipeline status
"""

import argparse
import logging
import os
import sys
from datetime import datetime

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

from .composer import load_compose_results, save_compose_queue
from .digest import send_daily_digest
from .excel_tracker import (
    append_to_skipped,
    get_applied_emails,
    get_discovery_with_emails,
    get_skipped_emails,
    get_pipeline_stats,
    init_all_sheets,
)
from .guardrails import filter_targets, print_filter_report
from .reply_monitor import check_for_replies, get_reply_stats
from .researcher import load_research_results, save_research_queue
from .scraper import scrape_until_target
from .sender import send_all
from .tiered_composer import build_compose_queue, get_tier
from .watchlist import (
    get_watchlist_summary,
    init_watchlist,
    load_watchlist,
    load_watchlist_hits,
)


def _setup_logging():
    log_dir = os.path.join(BASE_DIR, "data", "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"{datetime.now().strftime('%Y-%m-%d')}.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout),
        ],
    )


logger = logging.getLogger(__name__)


def cmd_scrape():
    """Scrape Twitter + LinkedIn via Apify. Guardrails filter at scrape time."""
    logger.info("=== SCRAPE ===")
    init_all_sheets()
    count = scrape_until_target(target_count=100)
    logger.info(f"Done. Posts with emails: {count}")


def cmd_prepare_research():
    """Filter targets through guardrails, save to research queue."""
    logger.info("=== PREPARE RESEARCH ===")
    targets = get_discovery_with_emails()
    already_applied = get_applied_emails()
    already_skipped = get_skipped_emails()

    new_targets = [
        t for t in targets
        if t["email"] not in already_applied and t["email"] not in already_skipped
    ]
    logger.info(f"Raw new targets: {len(new_targets)}")

    # GUARDRAILS: filter roles BEFORE spending time on research
    results = filter_targets(new_targets)
    print_filter_report(results)

    qualified = results["qualified"]
    rejected = results["rejected_role"] + results["rejected_email"]

    if rejected:
        logger.info(f"Guardrails blocked {len(rejected)} targets before research")
        for t in rejected:
            append_to_skipped(t)

    if qualified:
        path = save_research_queue(qualified)
        logger.info(f"Queue saved to {path}")
        logger.info(">>> Claude Code: research these and write to data/research_results.json")
    else:
        logger.info("No qualified targets.")


def cmd_prepare_compose():
    """Build tiered compose queue from researched targets."""
    logger.info("=== PREPARE COMPOSE (tiered) ===")
    qualified, skipped = load_research_results(min_relevance=5)

    for s in skipped:
        append_to_skipped(s)
    logger.info(f"Qualified: {len(qualified)}, Skipped: {len(skipped)}")

    if qualified:
        result = build_compose_queue(qualified)
        logger.info(f"Tier 1 (deep research): {len(result['tier_1'])}")
        logger.info(f"Tier 2 (company hooks): {len(result['tier_2'])}")
        logger.info(f"Tier 3 (template, done): {len(result['tier_3'])}")
        logger.info(">>> Claude Code: compose tier 1 (data/tier1_compose_queue.json) and tier 2 (data/tier2_compose_queue.json)")
    else:
        logger.info("No qualified targets.")


def cmd_send():
    """Send composed emails with CV attachments. Guardrails enforced. Dedup via applied.xlsx."""
    logger.info("=== SEND (with guardrails) ===")
    composed = load_compose_results()
    if not composed:
        logger.info("No emails to send.")
        return

    # GUARDRAILS: final check before sending
    results = filter_targets(composed)
    print_filter_report(results)

    qualified = results["qualified"]
    rejected = results["rejected_role"] + results["rejected_email"]

    if rejected:
        logger.info(f"Guardrails blocked {len(rejected)} targets")
        for t in rejected:
            append_to_skipped(t)

    if not qualified:
        logger.info("No qualified targets after guardrails.")
        return

    logger.info(f"Sending {len(qualified)} qualified targets...")
    sent = send_all(qualified)
    logger.info(f"Sent {sent} emails")


def cmd_check_replies():
    """Check Gmail for replies from outreach targets. Sends iMessage alerts."""
    logger.info("=== CHECK REPLIES ===")
    replies = check_for_replies(send_alerts=True)
    logger.info(f"Replies found: {len(replies)}")
    for r in replies:
        logger.info(f"  Reply from {r['from_email']}: {r['subject']}")


def cmd_watchlist():
    """Show dream company watchlist status."""
    logger.info("=== WATCHLIST ===")
    summary = get_watchlist_summary()
    print(summary)


def cmd_watchlist_init():
    """Initialize/reset the dream company watchlist."""
    logger.info("=== WATCHLIST INIT ===")
    path = init_watchlist()
    companies = load_watchlist()
    print(f"Watchlist initialized with {len(companies)} dream companies:")
    for c in companies:
        print(f"  [Tier {c['tier']}] {c['company']:20s} | Score: {c['trajectory_score']}/10 | {c['careers_url']}")


def cmd_digest():
    """Send iMessage daily digest with pipeline stats."""
    logger.info("=== DIGEST ===")
    reply_stats = get_reply_stats()
    logger.info(f"Reply stats: {reply_stats}")
    success = send_daily_digest()
    logger.info(f"Digest sent: {success}")


def cmd_status():
    """Full pipeline status report."""
    logger.info("=== STATUS ===")
    stats = get_pipeline_stats()
    reply_stats = get_reply_stats()

    print(f"\n{'='*60}")
    print(f"JOB AUTOPILOT v3 — STATUS")
    print(f"{'='*60}")
    print(f"Discovery:     {stats['total_discovered']} posts scraped")
    print(f"With email:    {stats['with_email']}")
    print(f"Skipped:       {stats['skipped']}")
    print(f"{'─'*60}")
    print(f"Emails sent:   {reply_stats['total_sent']}")
    print(f"Replies:       {reply_stats['replies']} ({reply_stats['reply_rate']})")
    print(f"Interviews:    {reply_stats['interviews']}")
    print(f"Dead:          {reply_stats['dead']}")
    print(f"{'─'*60}")

    # Watchlist status
    summary = get_watchlist_summary()
    print(f"\n{summary}")
    print(f"{'='*60}\n")


COMMANDS = {
    "scrape": cmd_scrape,
    "prepare-research": cmd_prepare_research,
    "prepare-compose": cmd_prepare_compose,
    "send": cmd_send,
    "check-replies": cmd_check_replies,
    "watchlist": cmd_watchlist,
    "watchlist-init": cmd_watchlist_init,
    "digest": cmd_digest,
    "status": cmd_status,
}


def main():
    _setup_logging()
    parser = argparse.ArgumentParser(description="Job Autopilot v3")
    parser.add_argument("command", choices=list(COMMANDS.keys()), help="Command to run")
    args = parser.parse_args()

    logger.info(f"Job Autopilot v3 - {args.command}")
    try:
        COMMANDS[args.command]()
    except Exception as e:
        logger.error(f"Failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
