"""
Send 100+ cold outreach emails via SMTP with PDF resume attachments.
Handles both composed targets (from JSON) and uncomposed targets (generates email).
"""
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
DATA_DIR = os.path.join(BASE_DIR, "data")
SENDER_EMAIL = "rishabh.balabomma@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
SENT_LOG = os.path.join(DATA_DIR, "sent_log.json")

SIGNATURE = """Rishabh Balabomma
Senior Product Manager | Currently at Motilal Oswal Financial Services

LinkedIn: https://www.linkedin.com/in/brishabhrao/ | Portfolio: https://boredfolio.com/ | GitHub: https://github.com/balabommablock-cpu/

Full disclosure: this email was sent by a Claude automation I built to reach out to potentially cool folks hiring in the domain. The interest is real, the outreach is just... efficient."""

VP_SIGNATURE = """Rishabh Balabomma
VP of Product | Currently at Motilal Oswal Financial Services

LinkedIn: https://www.linkedin.com/in/brishabhrao/ | Portfolio: https://boredfolio.com/ | GitHub: https://github.com/balabommablock-cpu/

Full disclosure: this email was sent by a Claude automation I built to reach out to potentially cool folks hiring in the domain. The interest is real, the outreach is just... efficient."""

LEADERSHIP_KEYWORDS = ["head", "director", "vp", "lead", "chief", "principal", "group pm", "staff", "founding"]


def is_leadership(role):
    role_lower = role.lower()
    return any(kw in role_lower for kw in LEADERSHIP_KEYWORDS)


def compose_email(target):
    """Generate a personalized email for a target without an existing draft."""
    company = target.get("company", "your company")
    role = target.get("role_mentioned", "Product Manager")
    person = target.get("person_name", "Hiring Team")
    post_text = target.get("post_text", "")
    leadership = is_leadership(role)

    # Personalize greeting
    first_name = person.split()[0] if person and person != "Hiring Team" else None
    greeting = f"Hi {first_name}," if first_name else f"Hi {company} team,"

    # Build subject
    if leadership:
        subject = f"{role} - 7 yrs AI + fintech, VP Product at Motilal Oswal"
    else:
        subject = f"{role} - AI PM with fintech background, Motilal Oswal"

    # Extract key details from post_text for personalization
    post_lower = post_text.lower()

    # Determine industry/domain hooks
    hooks = []
    if any(w in post_lower for w in ["fintech", "finance", "banking", "payments", "lending", "insurance", "trading"]):
        hooks.append("fintech_core")
    if any(w in post_lower for w in ["ai", "ml", "machine learning", "llm", "nlp", "intelligence"]):
        hooks.append("ai")
    if any(w in post_lower for w in ["health", "medical", "clinical", "patient", "care"]):
        hooks.append("health")
    if any(w in post_lower for w in ["data", "analytics", "platform", "infrastructure", "pipeline"]):
        hooks.append("data")
    if any(w in post_lower for w in ["b2b", "enterprise", "saas", "api"]):
        hooks.append("b2b")
    if any(w in post_lower for w in ["security", "compliance", "regulated", "legal"]):
        hooks.append("regulated")
    if any(w in post_lower for w in ["frontend", "react", "fullstack", "full-stack", "engineer"]):
        hooks.append("eng")

    # Build body based on domain hooks
    if "fintech_core" in hooks:
        opener = f"I've spent 7+ years building fintech products - from a cross-border trading platform at Motilal Oswal to embedded insurance distribution at Riskcovry (live on Ola and Flipkart). {company}'s work resonates."
    elif "ai" in hooks:
        opener = f"At Motilal Oswal I shipped an AI recommendation engine and a Customer Data Platform spanning 10M+ users. {company}'s AI-first approach is the kind of problem space I'm drawn to."
    elif "health" in hooks:
        opener = f"Regulated industries are my comfort zone - I've navigated SEBI, RBI, and FEMA compliance while building consumer-facing products for 10M+ users at Motilal Oswal. {company}'s work in healthcare requires the same regulatory muscle."
    elif "data" in hooks:
        opener = f"I built a Customer Data Platform at Motilal Oswal that unified identities across 5 business lines and 10M+ users. Data infrastructure that actually drives product decisions is what I do."
    elif "regulated" in hooks:
        opener = f"Compliance-heavy product development is my background - SEBI, RBI, FEMA at Motilal Oswal, and IRDA at Riskcovry. {company}'s regulated domain is familiar territory."
    elif "b2b" in hooks:
        opener = f"I've built B2B API platforms at Riskcovry (embedded insurance for Ola, Flipkart, IndusInd Bank) and enterprise-grade data products at Motilal Oswal. {company}'s B2B focus is a strong fit."
    elif "eng" in hooks:
        opener = f"I'm a PM who writes production code - Python, React/Next.js, and SQL. At Motilal Oswal I shipped an AI recommendation engine and CDP end-to-end. {company}'s engineering-heavy culture appeals to me."
    else:
        opener = f"I've spent 7+ years shipping AI-driven products and data platforms across fintech and insurance, reaching 10M+ users at Motilal Oswal Financial Services. {company}'s work caught my attention."

    # Add role-specific context
    if "eng" in hooks:
        middle = "I write Python and React, have shipped full-stack features alongside engineering teams, and bring the product context that makes technical decisions sharper."
    elif leadership:
        middle = "I currently manage a team of 5 PMs and own a portfolio spanning trading, advisory, and data products. Happy to bring that leadership context to a high-leverage role."
    else:
        middle = "I bring a mix of product strategy and hands-on technical ability - I've written production code, run A/B experiments, and navigated complex stakeholder environments."

    body = f"""{greeting}

{opener}

{middle}

I've attached my resume. Happy to dig into specifics on a 15-minute call if the profile looks interesting.

{VP_SIGNATURE if leadership else SIGNATURE}"""

    return {"subject": subject, "body": body}


def find_resume(company, role="Product Manager"):
    """Find a PDF resume matching the company name, or generate one on-the-fly."""
    os.makedirs(RESUME_DIR, exist_ok=True)

    safe = "".join(c if c.isalnum() or c in " _-" else "" for c in company).strip().replace(" ", "_")

    # Exact match
    pattern = os.path.join(RESUME_DIR, f"Rishabh_Balabomma_{safe}_*.pdf")
    matches = sorted(glob(pattern), key=os.path.getmtime, reverse=True)
    if matches:
        return matches[0]

    # Loose match
    for f in sorted(os.listdir(RESUME_DIR), key=lambda x: os.path.getmtime(os.path.join(RESUME_DIR, x)), reverse=True):
        if f.endswith(".pdf") and safe.lower() in f.lower():
            return os.path.join(RESUME_DIR, f)

    # NO FALLBACK to wrong company's resume. Generate fresh one instead.
    try:
        from src.cv_generator import generate_resume
        return generate_resume(role, company)
    except Exception as e:
        print(f"  Warning: could not generate resume for {company}: {e}")
        return None


def text_to_html(body):
    """Convert plain text email body to styled HTML."""
    if body.strip().startswith("<"):
        return body
    html = "<html><body style='font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6; color: #333;'>"
    for para in body.split("\n\n"):
        para = para.strip()
        if para:
            # Convert newlines within paragraph to <br>
            para = para.replace("\n", "<br>")
            # Convert URLs to links
            para = re.sub(r'(https?://\S+)', r'<a href="\1">\1</a>', para)
            html += f"<p>{para}</p>"
    html += "</body></html>"
    return html


def send_email(to_email, subject, body_html, resume_path, server):
    """Send email with PDF attachment via SMTP."""
    msg = MIMEMultipart("mixed")
    msg["From"] = f"Rishabh Balabomma <{SENDER_EMAIL}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg["List-Unsubscribe"] = f"<mailto:{SENDER_EMAIL}?subject=unsubscribe>"

    # HTML + plain text
    alt = MIMEMultipart("alternative")
    # Strip HTML for plain text version
    plain = re.sub(r'<[^>]+>', '', body_html).strip()
    alt.attach(MIMEText(plain, "plain"))
    alt.attach(MIMEText(body_html, "html"))
    msg.attach(alt)

    # Attach PDF
    if resume_path and os.path.exists(resume_path):
        with open(resume_path, "rb") as f:
            pdf = MIMEApplication(f.read(), _subtype="pdf")
        pdf.add_header("Content-Disposition", "attachment", filename=os.path.basename(resume_path))
        msg.attach(pdf)

    server.sendmail(SENDER_EMAIL, to_email, msg.as_string())


def load_sent_log():
    """Load set of already-sent emails."""
    if os.path.exists(SENT_LOG):
        with open(SENT_LOG) as f:
            return set(json.load(f))
    return set()


def save_sent_log(sent_set):
    with open(SENT_LOG, "w") as f:
        json.dump(sorted(sent_set), f, indent=2)


def main():
    if not APP_PASSWORD:
        print("ERROR: GMAIL_APP_PASSWORD not set in .env")
        sys.exit(1)

    # Collect all targets
    all_targets = {}  # email -> target dict (deduped)

    # 1. Load composed targets (have email_draft)
    for fname in ["compose_results.json", "batch2_compose_results.json", "batch3_compose_results.json"]:
        path = os.path.join(DATA_DIR, fname)
        if os.path.exists(path):
            with open(path) as f:
                for t in json.load(f):
                    if t.get("email_draft") and t.get("email"):
                        all_targets[t["email"]] = t

    composed_count = len(all_targets)
    print(f"Loaded {composed_count} pre-composed targets with email drafts.")

    # 2. Load remaining targets (need email composition)
    for fname in ["batch2_targets.json", "batch3_targets.json", "batch4_targets.json"]:
        path = os.path.join(DATA_DIR, fname)
        if os.path.exists(path):
            with open(path) as f:
                for t in json.load(f):
                    email = t.get("email", "")
                    if email and email not in all_targets:
                        # Compose email for this target
                        draft = compose_email(t)
                        t["email_draft"] = draft
                        all_targets[email] = t

    total = len(all_targets)
    print(f"Total unique targets: {total} ({total - composed_count} newly composed)")

    # Load sent log to skip already-sent
    already_sent = load_sent_log()
    to_send = [(e, t) for e, t in all_targets.items() if e not in already_sent]
    print(f"Already sent: {len(already_sent)} | Remaining to send: {len(to_send)}\n")

    if not to_send:
        print("All emails already sent!")
        return

    # Connect SMTP
    print("Connecting to Gmail SMTP...")
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(SENDER_EMAIL, APP_PASSWORD)
    print("SMTP connected.\n")

    sent = 0
    failed = 0

    for email, target in to_send:
        draft = target["email_draft"]
        subject = draft["subject"]
        body = draft["body"]
        company = target.get("company", "Unknown")

        body_html = text_to_html(body)
        resume = find_resume(company)
        resume_name = os.path.basename(resume) if resume else "NONE"

        try:
            send_email(email, subject, body_html, resume, server)
            sent += 1
            already_sent.add(email)
            print(f"[{sent:3d}] SENT -> {email} ({company}) | CV: {resume_name}")

            # Save progress every 5 sends
            if sent % 5 == 0:
                save_sent_log(already_sent)

            time.sleep(2)  # Rate limit

        except Exception as e:
            failed += 1
            print(f"[X]  FAIL -> {email} ({company}): {e}")
            # Reconnect if needed
            try:
                server.noop()
            except Exception:
                print("  Reconnecting SMTP...")
                try:
                    server = smtplib.SMTP("smtp.gmail.com", 587)
                    server.starttls()
                    server.login(SENDER_EMAIL, APP_PASSWORD)
                except Exception as re_e:
                    print(f"  Reconnect failed: {re_e}")
                    break
            time.sleep(3)

    # Save final log
    save_sent_log(already_sent)

    print(f"\n{'='*60}")
    print(f"DONE: {sent} sent, {failed} failed")
    print(f"Total sent (all time): {len(already_sent)}")
    print(f"{'='*60}")

    try:
        server.quit()
    except Exception:
        pass


if __name__ == "__main__":
    main()
