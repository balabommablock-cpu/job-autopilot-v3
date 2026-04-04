"""
HN Batch 2: January 2026 + additional targets from all threads.
Cold PM outreach to growing startups.
"""
import json
import os
import re
import smtplib
import time
import uuid
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from src.cv_generator import generate_resume
from src.designation import get_designation
from src.excel_tracker import append_to_applied, get_applied_emails
from src.tiered_composer import SIGNATURE_SPM, SIGNATURE_VP

SENDER_EMAIL = "rishabh.balabomma@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

HN_TARGETS_2 = [
    # === January 2026 HN targets ===
    {"email": "zohaib@resemble.ai", "company": "Resemble AI", "person_name": "Zohaib", "role_mentioned": "Product Lead", "post_text": "Foundation model for deepfake detection. Security AI. Hiring Product Lead and engineers in SF Bay Area.", "trajectory_score": 9},
    {"email": "jointheteam+pm+hn@fetlife.com", "company": "FetLife", "person_name": "Hiring Team", "role_mentioned": "Senior Product Manager", "post_text": "Largest social network with 10M+ members. Hiring Senior PM and DevOps. Remote.", "trajectory_score": 5},
    {"email": "hello@ploid.ai", "company": "Ploid AI", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI-first bioinformatics platform with agentic AI for life science researchers. Barcelona, Spain hybrid.", "trajectory_score": 8},
    {"email": "john.moberg@tandemhealth.ai", "company": "Tandem Health", "person_name": "John Moberg", "role_mentioned": "Product Manager", "post_text": "Clinician copilot automating medical record generation. AI health tech in Stockholm.", "trajectory_score": 8},
    {"email": "maksym@withlantern.com", "company": "Lantern", "person_name": "Maksym", "role_mentioned": "Product Manager", "post_text": "AI-powered revenue intelligence. Autonomous agents for B2B sales. NYC onsite.", "trajectory_score": 8},
    {"email": "hiring@artificialanalysis.ai", "company": "Artificial Analysis", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Independent AI benchmarking and insights provider. ML engineering in SF or Australia.", "trajectory_score": 9},
    {"email": "recruiting@starbridge.ai", "company": "Starbridge", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI platform turning data into reliable sales insights. Product, AI, and backend engineering. NYC or remote.", "trajectory_score": 8},
    {"email": "willem-hn@cleric.ai", "company": "Cleric", "person_name": "Willem", "role_mentioned": "Product Manager", "post_text": "AI SRE autonomously investigating production issues. Staff SWE and Head of Marketing. SF onsite.", "trajectory_score": 9},
    {"email": "info@premsys.ai", "company": "Premsys", "person_name": "Hiring Team", "role_mentioned": "GTM Partner", "post_text": "Secure on-prem AI for regulated industries. Founding Sales & GTM Partner. Remote US.", "trajectory_score": 8},
    {"email": "julian.berman@quantumrise.com", "company": "Quantum Rise", "person_name": "Julian Berman", "role_mentioned": "Product Manager", "post_text": "AI-forward consulting for middle market companies. Agentic AI solutions in Chicago or NYC.", "trajectory_score": 7},
    {"email": "valentin@ionworks.com", "company": "Ionworks", "person_name": "Valentin", "role_mentioned": "Product Manager", "post_text": "Battery simulation and optimization software for R&D teams. Founding engineering in Pittsburgh or remote US.", "trajectory_score": 7},
    {"email": "alexander@hatchet.run", "company": "Hatchet", "person_name": "Alexander", "role_mentioned": "Product Manager", "post_text": "Open-source platform for running background jobs at scale. Founding engineering in NYC or remote.", "trajectory_score": 7},
    {"email": "vance@blackbird.us", "company": "Blackbird", "person_name": "Vance", "role_mentioned": "Product Manager", "post_text": "Greenfield development shop building web and mobile apps for startups. Remote US or Europe.", "trajectory_score": 6},
    {"email": "sam@budgetsimple.com", "company": "BudgetSimple", "person_name": "Sam", "role_mentioned": "Product Manager", "post_text": "No-code app and site builder for personal finance coaches. Fullstack engineering, remote LATAM.", "trajectory_score": 5},
    {"email": "robert+hn26@ezra.fi", "company": "Ezra", "person_name": "Robert", "role_mentioned": "Product Manager", "post_text": "Sustainable finance platform with AI for climate solutions. Senior full-stack engineering, remote LATAM/US.", "trajectory_score": 7},
    {"email": "hello@modphone.ai", "company": "ModPhone.ai", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI-powered phone/SMS/email/chat platform for schools, cities, SMBs. Business development, remote US.", "trajectory_score": 7},
    {"email": "hello@zetier.com", "company": "Zetier", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Low-level systems and security tools. Vulnerability research and security engineering across US.", "trajectory_score": 6},
    {"email": "phil@eleostech.com", "company": "Eleos Technologies", "person_name": "Phil", "role_mentioned": "Product Manager", "post_text": "Mobile apps and systems for long-haul truck drivers. DNS consulting, remote US.", "trajectory_score": 5},
    {"email": "stanp@milaboratories.com", "company": "MiLaboratories", "person_name": "Stan", "role_mentioned": "Product Manager", "post_text": "OS for Biology processing terabytes of genomic data for antibody discovery. Bilbao Spain.", "trajectory_score": 7},
    {"email": "jobs@kyber.media", "company": "Kyber", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Open-source SDK for controlling remote machines. Multi-stream transport for teleoperation. Paris hybrid.", "trajectory_score": 7},
    {"email": "saia@saia.tech", "company": "Saia Agrobotics", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "State-of-the-art robotics for greenhouse automation. Netherlands.", "trajectory_score": 6},
    {"email": "gio@foundryrobotics.co.uk", "company": "Foundry Robotics", "person_name": "Gio", "role_mentioned": "Product Manager", "post_text": "Robotic solutions for manufacturing applications. Mechanical and robotics engineering in London.", "trajectory_score": 6},

    # === Additional targets from Feb/Mar/Apr that weren't in batch 1 ===
    {"email": "ben.hoffner-brodsky@midpage.ai", "company": "Midpage", "person_name": "Ben Hoffner-Brodsky", "role_mentioned": "Product Manager", "post_text": "Legal data catalog and citation system with AI. Senior software and data engineering in NYC.", "trajectory_score": 7},
    {"email": "alex@songscription.ai", "company": "Songscription", "person_name": "Alex", "role_mentioned": "Product Manager", "post_text": "AI music transcription and learning platform. Founding fullstack engineering in San Francisco.", "trajectory_score": 7},
    {"email": "roman@9mothers.com", "company": "9 Mothers Defense", "person_name": "Roman", "role_mentioned": "Product Manager", "post_text": "AI-driven turrets stopping hostile drones. Robotics engineering in Austin TX.", "trajectory_score": 7},
    {"email": "cbdo@rasalingham.com", "company": "LIFEGUARD Technologies", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI predicting wounded soldier survival outcomes. ML research engineering in UK remote.", "trajectory_score": 7},
    {"email": "dhanson@apexdp.com", "company": "Apex Dental Partners", "person_name": "D. Hanson", "role_mentioned": "Product Manager", "post_text": "Dental support organization with operational automation. Full-stack development in Dallas TX.", "trajectory_score": 5},
    {"email": "channon4@ford.com", "company": "Ford Motor Company", "person_name": "Channon", "role_mentioned": "Product Manager", "post_text": "Cloud infrastructure and agentic triage software. Cloud SRE engineering, remote US.", "trajectory_score": 6},
    {"email": "jobs@futo.org", "company": "FUTO", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Privacy-focused technology. Immich photo/video backup, Grayjay media aggregation. Austin TX and remote.", "trajectory_score": 6},
    {"email": "zach@sf-sauna.com", "company": "SF Sauna", "person_name": "Zach", "role_mentioned": "Product Manager", "post_text": "Battery-integrated sauna heating systems. Electrical engineering in SF Bay Area.", "trajectory_score": 4},
    {"email": "sam@graphite.dev", "company": "Graphite", "person_name": "Sam", "role_mentioned": "Product Manager", "post_text": "Code review platform integrating with Cursor and AI tools. Senior software engineering in NYC.", "trajectory_score": 8},
    {"email": "lucie@markerlearning.com", "company": "Marker Learning", "person_name": "Lucie", "role_mentioned": "Product Manager", "post_text": "AI-enhanced assessment platform for identifying learning differences. Lead full-stack engineering, remote US.", "trajectory_score": 7},
    {"email": "alex@river.com", "company": "River", "person_name": "Alex", "role_mentioned": "Product Manager", "post_text": "Bitcoin financial institution with custody and trading. Senior and staff engineering in SF, NYC, remote.", "trajectory_score": 7},
    {"email": "jeff@foxglove.dev", "company": "Foxglove", "person_name": "Jeff", "role_mentioned": "Product Manager", "post_text": "Data collection and analysis platform for robotics teams. Software engineers and GTM in SF and remote.", "trajectory_score": 8},
]


def compose_cold_pm_email(target):
    company = target.get("company", "your company")
    person = target.get("person_name", "Hiring Team")
    post_text = target.get("post_text", "").lower()
    score = target.get("trajectory_score", 5)

    first_name = person.split()[0] if person and person not in ("Hiring Team", "Founders") else None
    greeting = f"Hi {first_name}," if first_name else f"Hi {company} team,"

    leadership = score >= 8

    if any(w in post_text for w in ["ai", "ml", "llm", "intelligence", "model", "agent", "deepfake", "copilot"]):
        opener = f"I saw {company} on Hacker News and the AI-first approach resonated. I've shipped AI products to 10M+ users at Motilal Oswal — an AI recommendation engine, a CDP with ML-based segmentation, and a cross-border trading platform."
    elif any(w in post_text for w in ["fintech", "finance", "payment", "banking", "trading", "bitcoin", "climate"]):
        opener = f"Noticed {company} on HN — 7+ years in fintech products here. Built a cross-border trading platform at Motilal Oswal and embedded insurance at Riskcovry (live on Ola and Flipkart)."
    elif any(w in post_text for w in ["health", "medical", "clinical", "patient", "care", "pediatric", "genomic"]):
        opener = f"Saw {company} on Hacker News. I've navigated heavily regulated product environments (SEBI, RBI, FEMA) while building for 10M+ users. Regulated domains need the same muscle."
    elif any(w in post_text for w in ["robot", "hardware", "sensor", "drone", "turret"]):
        opener = f"Saw {company} on HN. I've shipped complex technical products spanning hardware-software integrations — trading terminals, cross-border payment systems at Motilal Oswal for 10M+ users."
    elif any(w in post_text for w in ["data", "analytics", "pipeline", "platform", "infrastructure", "simulation"]):
        opener = f"Noticed {company} on HN. I built a CDP at Motilal Oswal unifying identities across 5 business lines and 10M+ users. Data products that drive decisions are my thing."
    elif any(w in post_text for w in ["b2b", "enterprise", "saas", "api", "sdk"]):
        opener = f"Noticed {company} on HN. I've built B2B API platforms at scale — embedded insurance for Ola, Flipkart, IndusInd Bank at Riskcovry, and enterprise data products at Motilal Oswal."
    elif any(w in post_text for w in ["security", "defense", "vulnerability", "privacy"]):
        opener = f"Saw {company} on Hacker News. I've navigated regulated, security-sensitive domains — SEBI, RBI, FEMA compliance while building consumer products for 10M+ users at Motilal Oswal."
    else:
        opener = f"Came across {company} on Hacker News. I've spent 7+ years shipping AI-driven products and data platforms to 10M+ users at Motilal Oswal. Your work caught my attention."

    if leadership:
        subject = f"PM for {company} — 7 yrs AI products, VP at Motilal Oswal"
        sig = SIGNATURE_VP
    else:
        subject = f"PM for {company} — AI PM, shipped to 10M+ users"
        sig = SIGNATURE_SPM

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

    targets = [t for t in HN_TARGETS_2 if t["email"] not in already_sent]
    print(f"Batch 2 targets: {len(targets)} (filtered {len(HN_TARGETS_2) - len(targets)} dupes)")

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

    for i, target in enumerate(targets):
        email_addr = target["email"]
        company = target["company"]
        draft = target["email_draft"]
        role = target.get("role_mentioned", "Product Manager")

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
            print(f"[{sent:3d}] SENT -> {email_addr:40s} | {company}")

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
