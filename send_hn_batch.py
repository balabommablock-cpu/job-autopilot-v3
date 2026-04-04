"""
Send cold PM outreach to companies from Hacker News "Who is Hiring" threads.
These are growing startups — even if not hiring PMs explicitly, a cold PM pitch is appropriate.
"""
import json
import os
import smtplib
import time
import uuid
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from src.cv_generator import generate_resume
from src.designation import get_designation
from src.excel_tracker import append_to_applied, get_applied_emails
from src.tiered_composer import compose_tier_3, SIGNATURE_SPM, SIGNATURE_VP, is_leadership

SENDER_EMAIL = "rishabh.balabomma@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

# ══════════════════════════════════════════════════════════════════════════
# HN "Who is Hiring" targets — April, March, February 2026
# ══════════════════════════════════════════════════════════════════════════
HN_TARGETS = [
    # === PM/GTM ROLES (highest priority) ===
    {"email": "leo.green@wirescreen.ai", "company": "WireScreen", "person_name": "Leo Green", "role_mentioned": "Senior Product Manager", "post_text": "AI-powered geopolitical intelligence platform. Hiring Senior PM in NYC hybrid. $175k-$215k + equity.", "trajectory_score": 8},
    {"email": "travis@neurotone.com", "company": "Neurotone.ai", "person_name": "Travis", "role_mentioned": "Product Manager", "post_text": "AI auditory training for hearing aids. Hiring Product Manager for mobile-first app. Remote.", "trajectory_score": 7},
    {"email": "careers@memorang.com", "company": "Memorang", "person_name": "Hiring Team", "role_mentioned": "Technical Product Manager", "post_text": "AI learning platform and curriculum automation. Hiring Technical Product Managers and Agent Engineers in LA hybrid.", "trajectory_score": 7},
    {"email": "join@oneleet.com", "company": "Oneleet", "person_name": "Hiring Team", "role_mentioned": "GTM Engineer", "post_text": "All-in-one cybersecurity platform. Hiring GTM Engineer, remote US & NATO countries.", "trajectory_score": 7},
    {"email": "frank@fractional.ai", "company": "Fractional AI", "person_name": "Frank", "role_mentioned": "Forward-deployed PM", "post_text": "AI agents for enterprise workflows. Hiring forward-deployed PMs in SF, NYC, Raleigh-Durham, Dubai.", "trajectory_score": 9},

    # === AI/ML COMPANIES (high Anthropic trajectory) ===
    {"email": "founders@hyperspell.com", "company": "Hyperspell", "person_name": "Founders", "role_mentioned": "Product Manager", "post_text": "AI platform company building forward-deployed and AI engineering solutions in San Francisco.", "trajectory_score": 8},
    {"email": "ben@espresso.ai", "company": "Espresso AI", "person_name": "Ben", "role_mentioned": "Product Manager", "post_text": "Staff ML and infrastructure engineers for AI platform. Brooklyn and San Francisco based.", "trajectory_score": 8},
    {"email": "can@modal.com", "company": "Modal", "person_name": "Can", "role_mentioned": "Product Manager", "post_text": "Serverless cloud platform for AI/ML workloads. Product, system, and SDK engineering in SF and NYC.", "trajectory_score": 9},
    {"email": "hackernewshiring@atria.org", "company": "Atria", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Building agentic AI products. Product engineering, DevOps, platform engineering. Global remote and hybrid NYC.", "trajectory_score": 8},
    {"email": "hiring@vlm.run", "company": "VLM Run", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Infrastructure for production Vision-Language Model systems. AI/ML infrastructure in Santa Clara.", "trajectory_score": 9},
    {"email": "talati@getcultivate.ai", "company": "Cultivate AI", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI-powered senior software engineering in Durham NC. Building AI products.", "trajectory_score": 8},
    {"email": "benjamin@tufalabs.ai", "company": "Tufalabs", "person_name": "Benjamin", "role_mentioned": "Product Manager", "post_text": "Senior research/engineers for AI lab in Zurich. Building frontier AI research.", "trajectory_score": 9},
    {"email": "joel.schwarzmann@physicsx.ai", "company": "PhysicsX", "person_name": "Joel Schwarzmann", "role_mentioned": "Product Manager", "post_text": "Principal AI Engineer for physics-based AI. London, NY, and remote.", "trajectory_score": 8},
    {"email": "christina@goartemis.ai", "company": "Artemis", "person_name": "Christina", "role_mentioned": "Product Manager", "post_text": "AI-security stealth startup. Staff/principal engineers across backend and distributed systems in NYC.", "trajectory_score": 8},
    {"email": "gabriel@textql.com", "company": "TextQL", "person_name": "Gabriel", "role_mentioned": "Product Manager", "post_text": "Agentic data lakehouse for enterprise data queries. Senior platform/infrastructure engineering in NYC.", "trajectory_score": 8},
    {"email": "t@osaurus.ai", "company": "Osaurus", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Native macOS AI platform with local-first architecture. Building AI-native products.", "trajectory_score": 8},
    {"email": "saikumar@engineeringsquare.us", "company": "Engineering Square", "person_name": "Sai Kumar", "role_mentioned": "Product Manager", "post_text": "Production AI systems engineering in San Francisco.", "trajectory_score": 7},
    {"email": "roles@joinblueai.com", "company": "Blue AI", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Personal health and longevity OS with EHR. AI-powered health platform. Remote.", "trajectory_score": 7},
    {"email": "hn@korva.health", "company": "Korva", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI-native operating system for health plan administration. Founding team in NYC.", "trajectory_score": 7},
    {"email": "kimathi@deducta.ai", "company": "Deducta", "person_name": "Kimathi", "role_mentioned": "Product Manager", "post_text": "Data intelligence platform for enterprises. Senior frontend product engineering in London.", "trajectory_score": 7},
    {"email": "ben@doowii.io", "company": "Doowii", "person_name": "Ben", "role_mentioned": "Product Manager", "post_text": "AI analytics operating layer for education. Senior software engineering, remote US.", "trajectory_score": 7},
    {"email": "brent@silkline.ai", "company": "Silkline", "person_name": "Brent", "role_mentioned": "Product Manager", "post_text": "AI-first procurement platform for aerospace and defense. Senior software engineering in Seattle.", "trajectory_score": 8},

    # === TECH COMPANIES (good trajectory, relevant PM pitch) ===
    {"email": "jeff@foxglove.dev", "company": "Foxglove", "person_name": "Jeff", "role_mentioned": "Product Manager", "post_text": "Data collection and analysis platform for robotics teams. Software engineers, GTM roles in SF and remote.", "trajectory_score": 8},
    {"email": "recruiting@stackable.tech", "company": "Stackable", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Product Engineer for Web & UI. Data platform infrastructure in Germany/UK remote.", "trajectory_score": 7},
    {"email": "manish.gill@clickhouse.com", "company": "ClickHouse", "person_name": "Manish Gill", "role_mentioned": "Product Manager", "post_text": "Open-source columnar database for real-time analytics. Senior cloud software engineering, remote US.", "trajectory_score": 8},
    {"email": "sam@graphite.dev", "company": "Graphite", "person_name": "Sam", "role_mentioned": "Product Manager", "post_text": "Code review platform integrating with Cursor and AI tools. Senior software engineering in NYC.", "trajectory_score": 8},
    {"email": "jerry@numeralhq.com", "company": "Numeral", "person_name": "Jerry", "role_mentioned": "Product Manager", "post_text": "Software engineering for AI-powered fintech. Full-stack and AI team in NYC hybrid.", "trajectory_score": 7},
    {"email": "tim@radar.com", "company": "Radar Labs", "person_name": "Tim", "role_mentioned": "Product Manager", "post_text": "Geolocation developer tools platform. Software engineering across SRE, data, backend, mobile. Remote US and NYC.", "trajectory_score": 7},
    {"email": "alex@river.com", "company": "River", "person_name": "Alex", "role_mentioned": "Product Manager", "post_text": "Bitcoin financial institution with custody and trading. Senior and staff software engineering in SF, NYC, remote.", "trajectory_score": 7},
    {"email": "jason@uncountable.com", "company": "Uncountable", "person_name": "Jason", "role_mentioned": "Product Manager", "post_text": "R&D acceleration SaaS for materials science. Full-stack and LLM applications engineering in NY, SF, London, Munich.", "trajectory_score": 7},
    {"email": "pierre@hifilabs.co", "company": "HIFI Labs", "person_name": "Pierre", "role_mentioned": "Product Manager", "post_text": "Senior fullstack engineering and engineering management. Remote US.", "trajectory_score": 6},
    {"email": "jarred@found.com", "company": "Found", "person_name": "Jarred", "role_mentioned": "Product Manager", "post_text": "All-in-one financial toolkit for small businesses. Engineering, data, product roles in SF, NYC, remote.", "trajectory_score": 7},
    {"email": "thomas@arcol.io", "company": "Arcol", "person_name": "Thomas", "role_mentioned": "Product Manager", "post_text": "Collaborative 3D web-native architectural design tool. Senior software engineering in NYC, SF, remote.", "trajectory_score": 7},
    {"email": "jnapoli+hn@cvector.com", "company": "CVector", "person_name": "J. Napoli", "role_mentioned": "Product Manager", "post_text": "Economic optimization and AI for industrial plants. Full-stack and backend engineering in NYC.", "trajectory_score": 7},
    {"email": "jobs@scorecard.io", "company": "Scorecard AI", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI evaluation and testing platform. Founding engineering in San Francisco.", "trajectory_score": 8},
    {"email": "jobs+mar26@getbreezyapp.com", "company": "Breezy", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Modern field service software for HVAC companies. AI Product Engineer, remote US.", "trajectory_score": 6},
    {"email": "hiring@freightroll.com", "company": "FreightRoll", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI-first logistics technology. Software engineering in Elixir/Erlang, remote US.", "trajectory_score": 7},
    {"email": "careers@codspeed.io", "company": "CodSpeed", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Continuous performance optimization platform. Software engineering in Paris and remote Europe.", "trajectory_score": 7},
    {"email": "alisa@sagehealth.com", "company": "Sage", "person_name": "Alisa", "role_mentioned": "Product Manager", "post_text": "Hardware/software systems for elder care. Applied ML, software engineering in NYC hybrid.", "trajectory_score": 7},
    {"email": "founders@ciceroailaw.com", "company": "CiceroAI", "person_name": "Founders", "role_mentioned": "Product Manager", "post_text": "Operating system for law firm front office automation with AI. Founding engineering in Houston.", "trajectory_score": 7},
    {"email": "lucie@markerlearning.com", "company": "Marker Learning", "person_name": "Lucie", "role_mentioned": "Product Manager", "post_text": "AI-enhanced assessment platform for identifying learning differences. Lead full-stack engineering, remote US.", "trajectory_score": 7},
    {"email": "li@qc.ai", "company": "Quadrature", "person_name": "Li", "role_mentioned": "Product Manager", "post_text": "Quantitative trading and AI. Quant development in London, New York, Singapore.", "trajectory_score": 7},
    {"email": "katie@songscription.ai", "company": "Songscription", "person_name": "Katie", "role_mentioned": "Product Manager", "post_text": "AI music transcription and learning platform. Founding fullstack engineering in San Francisco.", "trajectory_score": 7},
    {"email": "marc.plouhinec@chartedsea.com", "company": "Charted Sea", "person_name": "Marc Plouhinec", "role_mentioned": "Product Manager", "post_text": "Platform scraping with anti-bot and captcha solutions. Senior product and platform engineering, remote.", "trajectory_score": 6},
    {"email": "careers@repspark.com", "company": "RepSpark", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "B2B wholesale e-commerce for apparel brands. Product engineering and management, remote US.", "trajectory_score": 6},
    {"email": "info@fusionbox.com", "company": "Fusionbox", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Enterprise software using Django and React. Python and TypeScript engineering, remote US.", "trajectory_score": 5},
    {"email": "kris.linquist@verkada.com", "company": "Verkada", "person_name": "Kris Linquist", "role_mentioned": "Product Manager", "post_text": "Cloud-based security platform with cameras and sensors. Frontend engineering in San Mateo CA.", "trajectory_score": 7},
    {"email": "work@quobyte.com", "company": "QUOBYTE", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Infrastructure and support engineering. Santa Clara and Berlin.", "trajectory_score": 5},
    {"email": "ayeeye.careers@gmail.com", "company": "Ayeeye", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Local-AI camera OS replacing cloud CCTV. Embedded firmware and OS engineering, remote UK/EU.", "trajectory_score": 7},
    {"email": "jack@splash.tech", "company": "Splash Tech", "person_name": "Jack", "role_mentioned": "Product Manager", "post_text": "Free-to-play gaming platform. Frontend/fullstack engineering, remote EU.", "trajectory_score": 5},
    {"email": "jacob@suppmatch.ai", "company": "SuppMatch", "person_name": "Jacob", "role_mentioned": "Product Manager", "post_text": "AI-powered supplement recommendation engine. Looking for CTO in Warsaw, Poland.", "trajectory_score": 6},
]


def compose_cold_pm_email(target: dict) -> dict:
    """Compose a cold PM outreach email for companies that may not have a PM posting."""
    company = target.get("company", "your company")
    person = target.get("person_name", "Hiring Team")
    post_text = target.get("post_text", "").lower()
    score = target.get("trajectory_score", 5)

    first_name = person.split()[0] if person and person not in ("Hiring Team", "Founders", "Founders") else None
    greeting = f"Hi {first_name}," if first_name else f"Hi {company} team,"

    # Determine if this is a leadership-level pitch
    leadership = score >= 8

    # Domain-aware opener
    if any(w in post_text for w in ["ai", "ml", "llm", "intelligence", "model", "agent"]):
        opener = f"I saw {company} on Hacker News and the AI-first approach resonated. I've shipped AI products to 10M+ users at Motilal Oswal — an AI recommendation engine, a CDP with ML-based segmentation, and a cross-border trading platform."
    elif any(w in post_text for w in ["fintech", "finance", "payment", "banking", "trading", "bitcoin"]):
        opener = f"Noticed {company} on HN — 7+ years in fintech products here. Built a cross-border trading platform at Motilal Oswal and embedded insurance at Riskcovry (live on Ola and Flipkart). Strong fit."
    elif any(w in post_text for w in ["health", "medical", "patient", "clinical", "care"]):
        opener = f"Saw {company} on Hacker News. I've navigated heavily regulated product environments (SEBI, RBI, FEMA) while building for 10M+ users. Regulated domains like healthcare need the same muscle."
    elif any(w in post_text for w in ["data", "analytics", "pipeline", "platform", "infrastructure"]):
        opener = f"Noticed {company} on HN. I built a Customer Data Platform at Motilal Oswal unifying identities across 5 business lines and 10M+ users. Data products that drive decisions are my thing."
    elif any(w in post_text for w in ["robotics", "hardware", "sensor", "embedded"]):
        opener = f"Saw {company} on HN. I've shipped complex technical products spanning hardware and software integrations — from trading terminals to cross-border payment systems at Motilal Oswal for 10M+ users."
    elif any(w in post_text for w in ["b2b", "enterprise", "saas", "api"]):
        opener = f"Noticed {company} on Hacker News. I've built B2B API platforms at scale — embedded insurance for Ola, Flipkart, IndusInd Bank at Riskcovry, and enterprise data products at Motilal Oswal."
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
    """Convert plain text to HTML."""
    import re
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

    # Filter targets
    targets = [t for t in HN_TARGETS if t["email"] not in already_sent]
    print(f"HN targets to send: {len(targets)} (filtered {len(HN_TARGETS) - len(targets)} dupes)")

    if not targets:
        print("No new targets!")
        return

    # Sort by trajectory score (highest first)
    targets.sort(key=lambda t: t.get("trajectory_score", 5), reverse=True)

    # Compose emails
    for t in targets:
        t["email_draft"] = compose_cold_pm_email(t)

    # Connect SMTP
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

        # Generate resume
        try:
            resume_path = generate_resume(role, company)
        except Exception as e:
            print(f"  Resume gen failed for {company}: {e}")
            resume_path = None

        # Build email
        msg = MIMEMultipart("mixed")
        msg["From"] = f"Rishabh Balabomma <{SENDER_EMAIL}>"
        msg["To"] = email_addr
        msg["Subject"] = draft["subject"]
        msg["List-Unsubscribe"] = f"<mailto:{SENDER_EMAIL}?subject=unsubscribe>"

        message_id = f"<{uuid.uuid4()}@gmail.com>"
        msg["Message-ID"] = message_id

        # HTML + plain text
        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(draft["body"], "plain"))
        alt.attach(MIMEText(text_to_html(draft["body"]), "html"))
        msg.attach(alt)

        # Attach resume
        if resume_path and os.path.exists(resume_path):
            with open(resume_path, "rb") as f:
                pdf = MIMEApplication(f.read(), _subtype="pdf")
            pdf.add_header("Content-Disposition", "attachment", filename=os.path.basename(resume_path))
            msg.attach(pdf)

        try:
            server.sendmail(SENDER_EMAIL, email_addr, msg.as_string())
            sent += 1
            print(f"[{sent:3d}] SENT -> {email_addr:40s} | {company}")

            # Log to applied.xlsx
            append_to_applied({
                "company": company,
                "role": role,
                "person": target.get("person_name", ""),
                "email": email_addr,
                "post_url": f"HN Who is Hiring",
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
