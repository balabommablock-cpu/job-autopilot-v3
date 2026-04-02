"""
iMessage notifications: daily stats digest and instant reply alerts.
Uses macOS osascript to send via Messages app.
"""

import logging
import os
import subprocess

from .excel_tracker import get_pipeline_stats

logger = logging.getLogger(__name__)


def _get_recipient() -> str:
    recipient = os.environ.get("IMESSAGE_RECIPIENT", "")
    if not recipient:
        raise RuntimeError("IMESSAGE_RECIPIENT environment variable not set")
    return recipient


def send_imessage(text: str) -> bool:
    """Send a message via macOS Messages app (iMessage)."""
    recipient = _get_recipient()
    escaped_text = text.replace('"', '\\"').replace("'", "'\\''")
    script = f'''
    tell application "Messages"
        set targetService to 1st account whose service type = iMessage
        set targetBuddy to participant "{recipient}" of targetService
        send "{escaped_text}" to targetBuddy
    end tell
    '''
    try:
        subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, timeout=30, check=True,
        )
        logger.info(f"iMessage sent to {recipient}")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"iMessage send failed: {e.stderr}")
        return False
    except Exception as e:
        logger.error(f"iMessage send failed: {e}")
        return False


def send_daily_digest() -> bool:
    """Send daily stats digest via iMessage."""
    stats = get_pipeline_stats()
    total_applied = stats["sent"] + stats["followups"] + stats["replied"] + stats["interviews"] + stats["dead"]

    message = (
        "Job Autopilot Daily Report\n"
        "\n"
        "Discovery\n"
        f"  Total scraped: {stats['total_discovered']}\n"
        f"  With emails: {stats['with_email']}\n"
        f"  Skipped: {stats['skipped']}\n"
        "\n"
        "Pipeline\n"
        f"  Emails sent: {total_applied}\n"
        f"  Awaiting reply: {stats['sent']}\n"
        f"  In follow-up: {stats['followups']}\n"
        f"  Replied: {stats['replied']}\n"
        f"  Interviews: {stats['interviews']}\n"
        f"  Dead: {stats['dead']}"
    )
    return send_imessage(message)


def send_reply_alert(from_addr: str, subject: str) -> bool:
    """Send instant alert when a reply is detected."""
    message = (
        "Reply Alert!\n"
        f"From: {from_addr}\n"
        f"Subject: {subject}\n"
        "Check Gmail for full reply."
    )
    return send_imessage(message)
