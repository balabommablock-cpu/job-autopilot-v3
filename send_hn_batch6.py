"""
HN Batch 6: October, November, December 2024 threads.
188 emails from agent research. Cold PM outreach with per-send dedup.
Target: reach 500 total emails.
"""
import os
import re
import smtplib
import time
import uuid
import random
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv
load_dotenv()

from src.cv_generator import generate_resume
from src.designation import get_designation
from src.excel_tracker import append_to_applied, get_applied_emails
from src.tiered_composer import SIGNATURE_SPM, SIGNATURE_VP

SENDER_EMAIL = "rishabh.balabomma@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

# Skip known bad/irrelevant emails
SKIP_EMAILS = {
    "jared@ycombinator.com", "dkislyuk@pinterest.com",
    "david.ganey@doordash.com", "matt.deangelo1@vivint.com",
    "76smxg.tinker.careers@us.af.mil", "gsupran@miami.edu",
    "cdecarolis@nrec.ri.cmu.edu", "nnishad@nrec.ri.cmu.edu",
    "sablosky@psc.edu", "my-hacker-news-username@quatt.io",
    "myfirstname.hannetel@meero.com", "demise-collar-lurk@duck.com",
    "whole-heap-justly@duck.com", "market.governed.civilization@metadao.fi",
    "apply@ccdmcases.com",  # freelancer posting
    "support@doshare.me",  # support address, not hiring
    "jobs@ai-rgus.com",  # position filled
}

# Import targets from the agent-generated file
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "data"))
from hn_hiring_emails import hn_hiring_contacts as HN_TARGETS_6

# Domain-aware email openers
DOMAIN_OPENERS = {
    "ai": [
        "Saw you're building in the AI space — the product challenges around model reliability and user trust are exactly what I specialize in.",
        "Your AI work caught my eye. I've shipped AI-driven products that required balancing technical depth with user-facing simplicity.",
        "The AI product landscape is evolving fast — I focus on turning model capabilities into products users actually adopt.",
    ],
    "fintech": [
        "Financial products need someone who understands both regulatory complexity and user experience — that's my background.",
        "I've shipped fintech products in a highly regulated environment and know how to move fast without breaking compliance.",
    ],
    "health": [
        "Healthcare products require deep empathy for users and careful navigation of constraints — I've done both at scale.",
        "Building in health tech is uniquely rewarding. I bring product rigor from financial services to mission-driven work.",
    ],
    "data": [
        "Data infrastructure products fascinate me — I've led products where the challenge was making complex systems feel simple.",
        "Your data platform work resonates. I've built products that bridge technical depth with business user accessibility.",
    ],
    "security": [
        "Security products are trust products — I bring experience building in regulated environments where trust is everything.",
    ],
    "devtools": [
        "Developer tools need a PM who thinks like a developer. I write production code and understand the DX challenges firsthand.",
        "Dev tools PMs are rare — I'm an engineer-turned-PM who still writes Python and React, and I obsess over developer experience.",
    ],
    "robotics": [
        "Hardware-software product integration is a fascinating challenge. I bring structured product thinking to complex systems.",
    ],
    "b2b": [
        "B2B product management is about deeply understanding workflows. I've built enterprise products that users actually love.",
        "Enterprise products done right require understanding both the buyer and the user — I've navigated both sides.",
    ],
}


def classify_domain(company, post_text):
    text = f"{company} {post_text}".lower()
    if any(w in text for w in ["ai", "ml", "llm", "model", "gpt", "agent", "neural", "deep learning", "inference", "generative"]):
        return "ai"
    if any(w in text for w in ["fintech", "financial", "banking", "payment", "credit", "trading", "invest"]):
        return "fintech"
    if any(w in text for w in ["health", "medical", "clinical", "patient", "pharma", "biotech", "drug", "genomic"]):
        return "health"
    if any(w in text for w in ["data", "database", "analytics", "warehouse", "pipeline", "etl", "observability"]):
        return "data"
    if any(w in text for w in ["security", "cyber", "threat", "fraud", "identity", "auth"]):
        return "security"
    if any(w in text for w in ["developer", "devtool", "sdk", "api", "cli", "terminal", "ide", "code", "runtime", "deploy"]):
        return "devtools"
    if any(w in text for w in ["robot", "autonomous", "hardware", "sensor", "drone"]):
        return "robotics"
    return "b2b"


def compose_cold_pm_email(target):
    company = target["company"]
    # Clean up messy company names from agent extraction
    if len(company) > 40:
        company = company.split("|")[0].split("(")[0].strip()[:40]
    person = target.get("person_name", "")
    post_text = target.get("post_text", "")
    domain = classify_domain(company, post_text)
    openers = DOMAIN_OPENERS.get(domain, DOMAIN_OPENERS["b2b"])
    opener = random.choice(openers)
    designation = get_designation(post_text)

    if designation == "VP of Product":
        sig = SIGNATURE_VP
    else:
        sig = SIGNATURE_SPM

    greeting = f"Hi {person}," if person and person != "Hiring Team" and len(person) < 30 else f"Hi {company.split('(')[0].strip()} team,"
    subject = f"PM who ships — interested in {company.split('(')[0].strip()[:30]}"

    body = f"""{greeting}

{opener}

I bring product strategy and hands-on technical ability — I write production Python and React, run experiments, and have navigated complex multi-stakeholder environments. I built this outreach pipeline with Claude as a weekend project. Resume attached.

Happy to do a 15-minute call if there's a fit.

{sig}"""

    return {"subject": subject, "body": body}


def text_to_html(body):
    html = "<html><body style='font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6; color: #333;'>"
    for para in body.split("\n\n"):
        para = para.strip()
        if para:
            para = para.replace("\n", "<br>")
            para = re.sub(r'(https?://\S+)', r'<a href="\1">\1</a>', para)
            html += f"<p>{para}</p>"
    html += "</body></html>"
    return html


def main():
    if not APP_PASSWORD:
        print("ERROR: GMAIL_APP_PASSWORD not set")
        return

    already_sent = get_applied_emails()
    print(f"Already sent to: {len(already_sent)} emails")

    # Dedup + filter
    seen_in_batch = set()
    targets = []
    for t in HN_TARGETS_6:
        email_lower = t["email"].strip().lower()
        if (email_lower not in already_sent
                and email_lower not in {e.lower() for e in SKIP_EMAILS}
                and email_lower not in seen_in_batch
                and t.get("trajectory_score", 0) >= 5):
            targets.append(t)
            seen_in_batch.add(email_lower)

    print(f"Batch 6 targets: {len(targets)} (filtered {len(HN_TARGETS_6) - len(targets)} dupes/skips)")

    if not targets:
        print("No new targets!")
        return

    targets.sort(key=lambda t: t.get("trajectory_score", 5), reverse=True)

    for t in targets:
        t["email_draft"] = compose_cold_pm_email(t)

    print("\nConnecting to Gmail SMTP...")
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(SENDER_EMAIL, APP_PASSWORD)
    print("Connected.\n")

    sent = 0
    failed = 0

    for target in targets:
        email_addr = target["email"]
        company = target["company"]
        if len(company) > 40:
            company = company.split("|")[0].split("(")[0].strip()[:40]
        draft = target["email_draft"]
        role = "Product Manager"

        try:
            resume_path = generate_resume(role, company)
        except Exception as e:
            print(f"  Resume gen failed for {company}: {e}")
            resume_path = None

        msg = MIMEMultipart("mixed")
        msg["From"] = f"Rishabh Balabomma <{SENDER_EMAIL}>"
        msg["To"] = email_addr
        msg["Subject"] = draft["subject"]
        msg["List-Unsubscribe"] = f"<mailto:{SENDER_EMAIL}?subject=unsubscribe>"

        message_id = f"<{uuid.uuid4()}@gmail.com>"
        msg["Message-ID"] = message_id

        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(draft["body"], "plain"))
        alt.attach(MIMEText(text_to_html(draft["body"]), "html"))
        msg.attach(alt)

        if resume_path and os.path.exists(resume_path):
            with open(resume_path, "rb") as f:
                pdf = MIMEApplication(f.read(), _subtype="pdf")
            pdf.add_header("Content-Disposition", "attachment", filename=os.path.basename(resume_path))
            msg.attach(pdf)

        try:
            server.sendmail(SENDER_EMAIL, email_addr, msg.as_string())
            sent += 1
            print(f"[{sent:3d}] SENT -> {email_addr:45s} | {company[:30]}")

            append_to_applied({
                "company": company,
                "role": role,
                "person": target.get("person_name", ""),
                "email": email_addr,
                "post_url": "HN Who is Hiring",
                "designation_used": get_designation(role),
                "subject_line": draft["subject"],
                "gmail_thread_id": message_id,
                "resume_path": resume_path or "",
            })

            time.sleep(3)

        except Exception as e:
            failed += 1
            print(f"[X]  FAIL -> {email_addr}: {e}")
            try:
                server.noop()
            except Exception:
                print("  Reconnecting...")
                try:
                    server = smtplib.SMTP("smtp.gmail.com", 587)
                    server.starttls()
                    server.login(SENDER_EMAIL, APP_PASSWORD)
                except Exception as re_e:
                    print(f"  Reconnect failed: {re_e}")
                    break
            time.sleep(3)

    try:
        server.quit()
    except Exception:
        pass

    print(f"\n{'='*60}")
    print(f"DONE: {sent} sent, {failed} failed")
    print(f"Total all-time: {len(already_sent) + sent}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
