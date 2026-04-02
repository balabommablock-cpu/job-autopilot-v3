"""
Gmail SMTP sender with rate limiting, warmup schedule, and PDF attachment.
Uses App Password for auth (no OAuth/credentials.json needed).
"""

import logging
import os
import smtplib
import time
import uuid
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import yaml

from .cv_generator import generate_resume
from .designation import get_designation
from .excel_tracker import append_to_applied, get_applied_emails, get_pipeline_stats

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))


def _load_config() -> dict:
    with open(os.path.join(BASE_DIR, "config.yaml")) as f:
        return yaml.safe_load(f)


def _get_smtp_connection() -> smtplib.SMTP:
    """Connect to Gmail SMTP with App Password."""
    config = _load_config()
    email = config["gmail"]["sender_email"]
    app_password = os.environ.get("GMAIL_APP_PASSWORD", "")
    if not app_password:
        raise RuntimeError(
            "GMAIL_APP_PASSWORD not set. Generate one at:\n"
            "Google Account > Security > 2-Step Verification > App passwords\n"
            "Then add to .env: GMAIL_APP_PASSWORD=your_app_password"
        )

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(email, app_password)
    return server


def _get_daily_limit() -> int:
    """Get daily send limit based on warmup week."""
    config = _load_config()
    warmup = config["gmail"]["warmup"]

    stats_path = os.path.join(BASE_DIR, "data", ".send_start_date")
    if os.path.exists(stats_path):
        with open(stats_path) as f:
            start = datetime.strptime(f.read().strip(), "%Y-%m-%d")
    else:
        start = datetime.now()
        os.makedirs(os.path.dirname(stats_path), exist_ok=True)
        with open(stats_path, "w") as f:
            f.write(start.strftime("%Y-%m-%d"))

    weeks = (datetime.now() - start).days // 7
    if weeks < 1:
        return warmup["week_1"]
    elif weeks < 2:
        return warmup["week_2"]
    elif weeks < 3:
        return warmup["week_3"]
    else:
        return warmup["week_4_plus"]


def _build_email(
    sender_email: str,
    sender_name: str,
    to_email: str,
    subject: str,
    body_text: str,
    resume_path: str = None,
) -> MIMEMultipart:
    """Build email message with optional PDF attachment. Includes Message-ID for threading."""
    msg = MIMEMultipart("mixed")
    msg["From"] = f"{sender_name} <{sender_email}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg["List-Unsubscribe"] = f"<mailto:{sender_email}?subject=unsubscribe>"

    # Generate stable Message-ID for follow-up threading
    message_id = f"<{uuid.uuid4()}@{sender_email.split('@')[1]}>"
    msg["Message-ID"] = message_id

    # HTML body
    html_body = body_text.replace("\n", "<br>\n")
    html_part = MIMEText(f"<html><body><p>{html_body}</p></body></html>", "html")
    text_part = MIMEText(body_text, "plain")

    alt = MIMEMultipart("alternative")
    alt.attach(text_part)
    alt.attach(html_part)
    msg.attach(alt)

    # Attach resume PDF
    if resume_path and os.path.exists(resume_path):
        with open(resume_path, "rb") as f:
            pdf_data = f.read()
        pdf_part = MIMEApplication(pdf_data, _subtype="pdf")
        pdf_filename = os.path.basename(resume_path)
        pdf_part.add_header("Content-Disposition", "attachment", filename=pdf_filename)
        msg.attach(pdf_part)
        logger.info(f"  Attached resume: {pdf_filename}")

    return msg


def send_email(server: smtplib.SMTP, target: dict) -> bool:
    """
    Send a single email with customized resume attached.
    Returns True on success.
    """
    config = _load_config()
    gmail_config = config["gmail"]

    # Generate customized resume
    role = target.get("role_mentioned", "Product Manager")
    company = target.get("company", "Unknown")
    research = target.get("research")
    resume_path = generate_resume(role, company, research)
    logger.info(f"  Generated resume: {resume_path}")

    # Build and send email
    draft = target.get("email_draft", {})
    subject = draft.get("subject", f"Re: {role} at {company}")
    body = draft.get("body", "")

    msg = _build_email(
        sender_email=gmail_config["sender_email"],
        sender_name=gmail_config["sender_name"],
        to_email=target["email"],
        subject=subject,
        body_text=body,
        resume_path=resume_path,
    )

    try:
        server.sendmail(gmail_config["sender_email"], target["email"], msg.as_string())
        message_id = msg["Message-ID"] or ""
        logger.info(f"  Sent to {target['email']} (Message-ID: {message_id})")

        # Log to applied.xlsx — single source of truth for dedup + follow-ups
        append_to_applied({
            "company": company,
            "role": role,
            "person": target.get("person_name", ""),
            "email": target["email"],
            "post_url": target.get("post_url", ""),
            "designation_used": get_designation(role),
            "subject_line": subject,
            "gmail_thread_id": message_id,
            "resume_path": resume_path,
        })
        return True

    except Exception as e:
        logger.error(f"  Send failed for {target['email']}: {e}")
        return False


def send_all(targets: list[dict]) -> int:
    """
    Send emails to all targets with rate limiting and warmup.
    Deduplicates against applied.xlsx — never sends to same email twice.
    Returns count of successfully sent emails.
    """
    config = _load_config()
    delay = config["gmail"]["delay_between_emails_seconds"]
    daily_limit = _get_daily_limit()

    # DEDUP: check applied.xlsx before sending
    already_sent = get_applied_emails()
    original_count = len(targets)
    targets = [t for t in targets if t.get("email") not in already_sent]
    skipped_dupes = original_count - len(targets)
    if skipped_dupes:
        logger.info(f"Dedup: skipped {skipped_dupes} already-sent emails")

    if not targets:
        logger.info("No new targets to send after dedup.")
        return 0

    server = _get_smtp_connection()
    sent_count = 0
    logger.info(f"Daily limit: {daily_limit} | Delay: {delay}s between emails | Targets: {len(targets)}")

    try:
        for i, target in enumerate(targets):
            if sent_count >= daily_limit:
                logger.warning(f"Daily limit of {daily_limit} reached. Stopping.")
                break

            logger.info(f"Sending {i + 1}/{len(targets)}: {target.get('company', 'Unknown')} -> {target.get('email')}")

            if send_email(server, target):
                sent_count += 1

            if i < len(targets) - 1:
                logger.info(f"  Waiting {delay}s before next send...")
                time.sleep(delay)
    finally:
        server.quit()

    logger.info(f"Sent {sent_count}/{len(targets)} emails today")
    return sent_count


def check_for_replies() -> list[dict]:
    """
    Check Gmail for replies using IMAP.
    Returns list of reply dicts.
    """
    import imaplib
    import email as email_lib

    from .excel_tracker import update_applied_status

    config = _load_config()
    gmail_email = config["gmail"]["sender_email"]
    app_password = os.environ.get("GMAIL_APP_PASSWORD", "")
    if not app_password:
        logger.error("GMAIL_APP_PASSWORD not set, cannot check replies")
        return []

    replies = []
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(gmail_email, app_password)
        mail.select("inbox")

        _, message_ids = mail.search(None, "UNSEEN")
        for msg_id in message_ids[0].split()[:50]:
            _, msg_data = mail.fetch(msg_id, "(RFC822)")
            msg = email_lib.message_from_bytes(msg_data[0][1])

            if msg.get("In-Reply-To"):
                from_addr = msg.get("From", "")
                subject = msg.get("Subject", "")
                replies.append({"from": from_addr, "subject": subject})

                # Extract email and update status
                if "<" in from_addr:
                    addr = from_addr.split("<")[1].rstrip(">")
                else:
                    addr = from_addr
                update_applied_status(addr, "replied")
                logger.info(f"  Reply detected from: {from_addr}")

        mail.logout()
    except Exception as e:
        logger.error(f"Reply check failed: {e}")

    return replies
