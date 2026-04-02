"""
Auto follow-ups via Gmail SMTP at Day 5, 12, 20.
Saves follow-up queue for Claude Code to compose, then sends.
Uses In-Reply-To and References headers for proper threading.
"""

import json
import logging
import os
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import yaml

from .excel_tracker import get_applied_for_followup, update_applied_status

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
FOLLOWUP_QUEUE_PATH = os.path.join(BASE_DIR, "data", "followup_queue.json")
FOLLOWUP_RESULTS_PATH = os.path.join(BASE_DIR, "data", "followup_results.json")


def _load_config() -> dict:
    with open(os.path.join(BASE_DIR, "config.yaml")) as f:
        return yaml.safe_load(f)


def _get_smtp_connection() -> smtplib.SMTP:
    config = _load_config()
    email = config["gmail"]["sender_email"]
    app_password = os.environ.get("GMAIL_APP_PASSWORD", "")
    if not app_password:
        raise RuntimeError("GMAIL_APP_PASSWORD not set")
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(email, app_password)
    return server


def save_followup_queue() -> str:
    """Find all targets needing follow-ups and save to JSON for Claude Code."""
    config = _load_config()
    followup_config = config["followup"]

    queue = []

    # Follow-up 1: sent for >= nudge_1_days
    for t in get_applied_for_followup("sent", followup_config["nudge_1_days"]):
        t["followup_type"] = "followup_1"
        queue.append(t)

    # Follow-up 2
    gap_2 = followup_config["nudge_2_days"] - followup_config["nudge_1_days"]
    for t in get_applied_for_followup("followup_1", gap_2):
        t["followup_type"] = "followup_2"
        queue.append(t)

    # Follow-up 3
    gap_3 = followup_config["close_loop_days"] - followup_config["nudge_2_days"]
    for t in get_applied_for_followup("followup_2", gap_3):
        t["followup_type"] = "followup_3"
        queue.append(t)

    os.makedirs(os.path.dirname(FOLLOWUP_QUEUE_PATH), exist_ok=True)
    with open(FOLLOWUP_QUEUE_PATH, "w") as f:
        json.dump(queue, f, indent=2)

    logger.info(f"Saved {len(queue)} follow-ups to queue")

    # Also mark dead: followup_3 for >= 7 days
    dead_count = 0
    for t in get_applied_for_followup("followup_3", 7):
        update_applied_status(t["email"], "dead")
        dead_count += 1

    if dead_count:
        logger.info(f"Marked {dead_count} as dead")

    return FOLLOWUP_QUEUE_PATH


def send_followups() -> dict:
    """Send follow-ups from compose results JSON."""
    if not os.path.exists(FOLLOWUP_RESULTS_PATH):
        logger.error(f"Followup results not found at {FOLLOWUP_RESULTS_PATH}")
        return {"sent": 0}

    with open(FOLLOWUP_RESULTS_PATH) as f:
        results = json.load(f)

    config = _load_config()
    gmail_config = config["gmail"]
    delay = gmail_config["delay_between_emails_seconds"]

    server = _get_smtp_connection()
    sent = 0

    try:
        for target in results:
            draft = target.get("draft", {})
            if not draft:
                continue

            # Build HTML follow-up with threading headers
            msg = MIMEMultipart("alternative")
            msg["From"] = f'{gmail_config["sender_name"]} <{gmail_config["sender_email"]}>'
            msg["To"] = target["email"]
            msg["Subject"] = draft["subject"]

            # Thread with original email using Message-ID stored in applied.xlsx
            original_msg_id = target.get("gmail_thread_id", "")
            if original_msg_id:
                msg["In-Reply-To"] = original_msg_id
                msg["References"] = original_msg_id

            # Plain text + HTML versions
            body_text = draft["body"]
            msg.attach(MIMEText(body_text, "plain"))
            html_body = body_text.replace("\n", "<br>\n")
            msg.attach(MIMEText(
                f"<html><body style='font-family: Arial, sans-serif; font-size: 14px; "
                f"line-height: 1.6; color: #333;'><p>{html_body}</p></body></html>",
                "html",
            ))

            try:
                server.sendmail(gmail_config["sender_email"], target["email"], msg.as_string())
                update_applied_status(target["email"], target["followup_type"])
                sent += 1
                logger.info(f"Followup sent to {target['email']} (threaded: {bool(original_msg_id)})")
                time.sleep(delay)
            except Exception as e:
                logger.error(f"Followup send failed for {target['email']}: {e}")
    finally:
        server.quit()

    return {"sent": sent}
