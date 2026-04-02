"""
Reply monitoring with instant iMessage alerts.
Checks Gmail inbox for replies to outreach emails.
Sends instant alert via iMessage when a reply is detected.
Updates applied.xlsx status.
"""

import email as email_lib
import imaplib
import logging
import os
import re
from datetime import datetime

from .digest import send_imessage
from .excel_tracker import get_applied_emails, update_applied_status

logger = logging.getLogger(__name__)


def _get_imap_connection():
    """Connect to Gmail IMAP."""
    app_password = os.environ.get("GMAIL_APP_PASSWORD", "")
    if not app_password:
        raise RuntimeError("GMAIL_APP_PASSWORD not set")

    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login("rishabh.balabomma@gmail.com", app_password)
    return mail


def check_for_replies(send_alerts: bool = True) -> list[dict]:
    """
    Check Gmail inbox for replies from people we've emailed.
    Sends iMessage alert for each reply.
    Updates applied.xlsx status to 'replied'.

    Returns list of reply dicts.
    """
    applied_emails = get_applied_emails()
    if not applied_emails:
        logger.info("No sent emails to check replies for.")
        return []

    replies = []

    try:
        mail = _get_imap_connection()
        mail.select("inbox")

        # Search for recent unread emails
        _, message_ids = mail.search(None, "UNSEEN")
        if not message_ids[0]:
            logger.info("No unread emails.")
            mail.logout()
            return []

        msg_ids = message_ids[0].split()
        logger.info(f"Checking {len(msg_ids)} unread emails for replies...")

        for msg_id in msg_ids[:100]:  # Cap at 100
            try:
                _, msg_data = mail.fetch(msg_id, "(RFC822)")
                msg = email_lib.message_from_bytes(msg_data[0][1])

                from_header = msg.get("From", "")
                subject = msg.get("Subject", "")
                date = msg.get("Date", "")

                # Extract email address from From header
                from_email = ""
                if "<" in from_header:
                    from_email = from_header.split("<")[1].rstrip(">").lower()
                else:
                    from_email = from_header.strip().lower()

                # Check if this sender is someone we emailed
                if from_email in applied_emails:
                    # Get body preview
                    body_preview = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body_preview = part.get_payload(decode=True).decode("utf-8", errors="replace")[:200]
                                break
                    else:
                        body_preview = msg.get_payload(decode=True).decode("utf-8", errors="replace")[:200]

                    reply = {
                        "from": from_header,
                        "from_email": from_email,
                        "subject": subject,
                        "date": date,
                        "preview": body_preview.strip(),
                        "detected_at": datetime.now().isoformat(),
                    }
                    replies.append(reply)

                    # Update status in applied.xlsx
                    update_applied_status(from_email, "replied")
                    logger.info(f"Reply detected from {from_email}: {subject}")

                    # Send instant iMessage alert
                    if send_alerts:
                        _send_reply_alert(reply)

            except Exception as e:
                logger.error(f"Error processing message {msg_id}: {e}")
                continue

        mail.logout()

    except Exception as e:
        logger.error(f"IMAP connection failed: {e}")

    if replies:
        logger.info(f"Found {len(replies)} replies!")
    else:
        logger.info("No replies from outreach targets.")

    return replies


def _send_reply_alert(reply: dict):
    """Send instant iMessage alert for a reply."""
    preview = reply["preview"][:100]
    if len(reply["preview"]) > 100:
        preview += "..."

    message = (
        f"REPLY ALERT\n"
        f"\n"
        f"From: {reply['from']}\n"
        f"Subject: {reply['subject']}\n"
        f"\n"
        f"Preview: {preview}\n"
        f"\n"
        f"Check Gmail NOW - don't let this sit!"
    )

    success = send_imessage(message)
    if success:
        logger.info(f"iMessage alert sent for reply from {reply['from_email']}")
    else:
        logger.warning(f"Failed to send iMessage alert for {reply['from_email']}")


def get_reply_stats() -> dict:
    """Get reply statistics."""
    from .excel_tracker import get_pipeline_stats
    stats = get_pipeline_stats()

    total_sent = stats["sent"] + stats["followups"] + stats["replied"] + stats["interviews"]
    reply_rate = (stats["replied"] / total_sent * 100) if total_sent > 0 else 0

    return {
        "total_sent": total_sent,
        "replies": stats["replied"],
        "interviews": stats["interviews"],
        "reply_rate": f"{reply_rate:.1f}%",
        "dead": stats["dead"],
    }
