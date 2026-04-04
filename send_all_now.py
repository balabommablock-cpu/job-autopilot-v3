"""
Send all outreach Gmail drafts with matching PDF resume via SMTP.
Reads drafts via Gmail MCP data, sends via SMTP with attachment.
"""
import base64
import json
import os
import re
import smtplib
import sys
import time
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from glob import glob

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESUME_DIR = os.path.join(BASE_DIR, "data", "resumes")
SENDER_EMAIL = "rishabh.balabomma@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

# All targets from all batches
DATA_DIR = os.path.join(BASE_DIR, "data")


def load_all_targets():
    """Load all targets from compose_results and batch files."""
    targets = []

    # Batch 1
    path = os.path.join(DATA_DIR, "compose_results.json")
    if os.path.exists(path):
        with open(path) as f:
            for t in json.load(f):
                if t.get("email_draft"):
                    targets.append(t)

    # Batch 2
    path = os.path.join(DATA_DIR, "batch2_compose_results.json")
    if os.path.exists(path):
        with open(path) as f:
            for t in json.load(f):
                if t.get("email_draft"):
                    targets.append(t)

    # Batch 3
    path = os.path.join(DATA_DIR, "batch3_compose_results.json")
    if os.path.exists(path):
        with open(path) as f:
            for t in json.load(f):
                if t.get("email_draft"):
                    targets.append(t)

    return targets


def load_extra_targets():
    """Load targets that were composed inline (batch 2/3 skipped + batch 4).
    These were drafted directly via Gmail MCP without compose_results entries.
    We need to reconstruct from the target files.
    """
    extra = []

    # Batch 2 targets (all)
    path = os.path.join(DATA_DIR, "batch2_targets.json")
    if os.path.exists(path):
        with open(path) as f:
            extra.extend(json.load(f))

    # Batch 3 targets (all)
    path = os.path.join(DATA_DIR, "batch3_targets.json")
    if os.path.exists(path):
        with open(path) as f:
            extra.extend(json.load(f))

    # Batch 4 targets
    path = os.path.join(DATA_DIR, "batch4_targets.json")
    if os.path.exists(path):
        with open(path) as f:
            extra.extend(json.load(f))

    return extra


def find_resume_for_company(company, role="Product Manager"):
    """Find a PDF resume matching the company name, or generate one on-the-fly."""
    os.makedirs(RESUME_DIR, exist_ok=True)

    safe_company = "".join(c if c.isalnum() or c in " _-" else "" for c in company).strip().replace(" ", "_")

    # Search for matching resume
    pattern = os.path.join(RESUME_DIR, f"Rishabh_Balabomma_{safe_company}_*.pdf")
    matches = sorted(glob(pattern), key=os.path.getmtime, reverse=True)
    if matches:
        return matches[0]

    # Try looser match
    for f in sorted(os.listdir(RESUME_DIR), key=lambda x: os.path.getmtime(os.path.join(RESUME_DIR, x)), reverse=True):
        if f.endswith(".pdf") and safe_company.lower() in f.lower():
            return os.path.join(RESUME_DIR, f)

    # NO FALLBACK to wrong company's resume. Generate fresh one instead.
    try:
        from src.cv_generator import generate_resume
        return generate_resume(role, company)
    except Exception as e:
        print(f"  Warning: could not generate resume for {company}: {e}")
        return None


def send_email(to_email, subject, body_html, resume_path, server):
    """Send a single email with PDF attachment via SMTP."""
    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = to_email
    msg["Subject"] = subject

    # HTML body
    msg.attach(MIMEText(body_html, "html"))

    # Attach PDF
    if resume_path and os.path.exists(resume_path):
        with open(resume_path, "rb") as f:
            pdf = MIMEApplication(f.read(), _subtype="pdf")
        pdf.add_header("Content-Disposition", "attachment", filename=os.path.basename(resume_path))
        msg.attach(pdf)

    server.sendmail(SENDER_EMAIL, to_email, msg.as_string())
    return True


def main():
    if not APP_PASSWORD:
        print("ERROR: GMAIL_APP_PASSWORD not set in .env")
        sys.exit(1)

    # Connect to SMTP
    print("Connecting to Gmail SMTP...")
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(SENDER_EMAIL, APP_PASSWORD)
    print("SMTP connected.\n")

    # Load composed targets (these have email_draft with subject + body)
    composed = load_all_targets()
    composed_emails = {t["email"] for t in composed}
    print(f"Loaded {len(composed)} composed targets with email drafts.\n")

    sent = 0
    failed = 0

    # Send composed targets first
    for t in composed:
        email = t["email"]
        draft = t["email_draft"]
        subject = draft["subject"]
        body = draft["body"]
        company = t.get("company", "Unknown")

        # Convert plain text body to HTML
        if not body.strip().startswith("<"):
            body_html = "<html><body style='font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6; color: #333;'>"
            for para in body.split("\n\n"):
                para = para.strip()
                if para:
                    # Convert URLs to links
                    para = re.sub(
                        r'(https?://\S+)',
                        r'<a href="\1">\1</a>',
                        para
                    )
                    body_html += f"<p>{para}</p>"
            body_html += "</body></html>"
        else:
            body_html = body

        resume = find_resume_for_company(company)

        try:
            send_email(email, subject, body_html, resume, server)
            sent += 1
            resume_name = os.path.basename(resume) if resume else "NONE"
            print(f"[{sent}] SENT -> {email} ({company}) | CV: {resume_name}")
            time.sleep(2)  # Rate limit
        except Exception as e:
            failed += 1
            print(f"[X] FAIL -> {email} ({company}): {e}")
            # Reconnect if needed
            try:
                server.noop()
            except Exception:
                print("  Reconnecting SMTP...")
                server = smtplib.SMTP("smtp.gmail.com", 587)
                server.starttls()
                server.login(SENDER_EMAIL, APP_PASSWORD)
            time.sleep(3)

    print(f"\n{'='*60}")
    print(f"COMPOSED BATCH DONE: {sent} sent, {failed} failed")
    print(f"{'='*60}\n")

    # Now handle the inline-drafted emails (those without compose_results entries)
    # These were drafted directly in Gmail. We'll skip re-sending duplicates.
    print("Composed targets sent. Remaining drafts are in Gmail Drafts folder.")
    print(f"Total emails sent with PDF attachments: {sent}")

    server.quit()


if __name__ == "__main__":
    main()
