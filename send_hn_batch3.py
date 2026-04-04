"""
HN Batch 3: October, November, December 2025 threads.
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

HN_TARGETS_3 = [
    # AI-first companies (high trajectory)
    {"email": "careers@datalab.to", "company": "Datalab", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Open-weight SOTA models for document intelligence. AI/ML company in NYC.", "trajectory_score": 9},
    {"email": "hiring@artificialanalysis.ai", "company": "Artificial Analysis", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Independent AI benchmarking and insights provider. ML engineering in SF.", "trajectory_score": 9},
    {"email": "recruiting@starbridge.ai", "company": "Starbridge", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI platform turning data into reliable sales insights. NYC or remote.", "trajectory_score": 8},
    {"email": "willem-hn@cleric.ai", "company": "Cleric", "person_name": "Willem", "role_mentioned": "Product Manager", "post_text": "AI SRE autonomously investigating production issues. Staff SWE and marketing. SF onsite.", "trajectory_score": 9},
    {"email": "talent@planting.space", "company": "PlantingSpace", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI system for analysts using symbolic reasoning. Remote EU timezone.", "trajectory_score": 8},
    {"email": "gray@netail.ai", "company": "Profitmind", "person_name": "Gray", "role_mentioned": "Product Manager", "post_text": "Massive-scale ecommerce datasets for AI training. Remote or Pittsburgh.", "trajectory_score": 8},
    {"email": "gerad@gladly.ai", "company": "Gladly", "person_name": "Gerad", "role_mentioned": "Product Manager", "post_text": "Retail customer service AI platform. Remote US, Colombia, Argentina.", "trajectory_score": 8},
    {"email": "adrian@kadoa.com", "company": "Kadoa", "person_name": "Adrian", "role_mentioned": "Product Manager", "post_text": "AI-powered web scraping automation platform. Remote.", "trajectory_score": 8},
    {"email": "careers@adalat.ai", "company": "Adalat AI", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI platform transforming India's judicial system. Remote.", "trajectory_score": 8},
    {"email": "swaroop@oryo.io", "company": "Oryo", "person_name": "Swaroop", "role_mentioned": "Product Manager", "post_text": "GenAI security and agentic AI risk management. Remote US.", "trajectory_score": 9},
    {"email": "careers@strum-ai.com", "company": "Strum AI", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI-first supply chain forecasting and planning platform.", "trajectory_score": 8},
    {"email": "careers@credcore.com", "company": "CredCore", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI analysis of credit agreements. Remote or onsite US/EU.", "trajectory_score": 7},
    {"email": "mel@gaia-ai.eco", "company": "Gaia AI", "person_name": "Mel", "role_mentioned": "Product Manager", "post_text": "GreenTech hardware and software for forestry using AI. Boston.", "trajectory_score": 7},
    {"email": "lukasz@trypango.ai", "company": "Pango", "person_name": "Lukasz", "role_mentioned": "Product Manager", "post_text": "Agentic OS for e-commerce logistics. Stockholm hybrid.", "trajectory_score": 8},
    {"email": "mabelanger+hn@biasafe.ai", "company": "BIASafe AI", "person_name": "M. Belanger", "role_mentioned": "Product Manager", "post_text": "Quantitative portfolio management with AI. Montreal onsite.", "trajectory_score": 7},
    {"email": "connect@smart11.ai", "company": "Smart11", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI-powered soccer learning through video analysis. Netherlands or remote.", "trajectory_score": 7},
    {"email": "zohaib@resemble.ai", "company": "Resemble AI", "person_name": "Zohaib", "role_mentioned": "Product Lead", "post_text": "Foundation model for deepfake detection. Security AI. Product Lead in SF Bay Area.", "trajectory_score": 9},
    {"email": "sijmen@ascento.ai", "company": "Ascento", "person_name": "Sijmen", "role_mentioned": "Product Manager", "post_text": "Autonomous outdoor security robots with AI. Remote Zurich.", "trajectory_score": 8},

    # Tech companies
    {"email": "phil@paradedb.com", "company": "ParadeDB", "person_name": "Phil", "role_mentioned": "Product Manager", "post_text": "Postgres extension for full-text search and analytics. SF or remote.", "trajectory_score": 7},
    {"email": "jared.silver@brilliant.org", "company": "Brilliant.org", "person_name": "Jared Silver", "role_mentioned": "Product Manager", "post_text": "Interactive STEM learning platform. Remote North America, SF, NYC.", "trajectory_score": 7},
    {"email": "neha.pandit@tryhackme.com", "company": "TryHackMe", "person_name": "Neha Pandit", "role_mentioned": "Product Manager", "post_text": "Gamified cybersecurity training platform. Remote UK/EU.", "trajectory_score": 7},
    {"email": "mark@ongoody.com", "company": "Goody", "person_name": "Mark", "role_mentioned": "Product Manager", "post_text": "Gifting commerce platform. Remote.", "trajectory_score": 6},
    {"email": "launch@postmatch.io", "company": "PostMatch.io", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "SaaS for customer acquisition in B2B. Remote USA/Canada.", "trajectory_score": 6},
    {"email": "john.macdonald@bonsairobotics.ai", "company": "Bonsai Robotics", "person_name": "John MacDonald", "role_mentioned": "Product Manager", "post_text": "Outdoor autonomy stack for agricultural deployments. Hybrid Bay Area.", "trajectory_score": 7},
    {"email": "jonathan.meed@culturebiosciences.com", "company": "Culture Biosciences", "person_name": "Jonathan Meed", "role_mentioned": "Product Manager", "post_text": "Cloud-connected bioreactor systems for biotech. Hybrid South SF.", "trajectory_score": 6},
    {"email": "hn@rectanglehq.com", "company": "Rectangle", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Supply chain automation and coordination platform. Chicago, SF, NY.", "trajectory_score": 7},
    {"email": "hiring-dev@narrative.io", "company": "Narrative I/O", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Data collaboration and marketplace platform. Remote with 4hr EST overlap.", "trajectory_score": 7},
    {"email": "recruitment@cleverbase.com", "company": "Cleverbase", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Digital identity wallet and trust services. Remote or The Hague.", "trajectory_score": 6},
    {"email": "apply@luciaprotocol.com", "company": "Lucia Protocol", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "SDK collecting enhanced visitor data for growth. Remote.", "trajectory_score": 6},
    {"email": "hn@silkline.ai", "company": "Silkline", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "AI-first hardware supply chain platform. Chicago or Seattle onsite.", "trajectory_score": 8},
    {"email": "hiring@healthyrapport.com", "company": "Rapport", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Healthcare payment infrastructure platform. Remote US.", "trajectory_score": 6},
    {"email": "karl@perpay.com", "company": "Perpay", "person_name": "Karl", "role_mentioned": "Product Manager", "post_text": "Financial products backed by paycheck deposit. Philadelphia onsite.", "trajectory_score": 6},
    {"email": "hn@phrasing.app", "company": "Phrasing", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Language learning application. Remote Europe.", "trajectory_score": 5},
    {"email": "info@premsys.ai", "company": "Premsys", "person_name": "Hiring Team", "role_mentioned": "GTM Partner", "post_text": "Secure on-prem AI for regulated industries. Remote US.", "trajectory_score": 8},
    {"email": "nels@communityscale.com", "company": "CommunityScale", "person_name": "Nels", "role_mentioned": "Product Manager", "post_text": "Housing forecast tools for urban planning. Remote US.", "trajectory_score": 5},
    {"email": "giu@pinetree.so", "company": "Pinetree", "person_name": "Giu", "role_mentioned": "Product Manager", "post_text": "Crypto-native video platform with creator ownership. Remote North America.", "trajectory_score": 5},
    {"email": "alistair.clark@devyce.co.uk", "company": "Devyce", "person_name": "Alistair Clark", "role_mentioned": "Product Manager", "post_text": "Cloud-based phone system for businesses. London.", "trajectory_score": 5},
    {"email": "young-ju.lee@watchful.co.nz", "company": "Watchful", "person_name": "Young-Ju Lee", "role_mentioned": "Product Manager", "post_text": "Software monitoring platform. Auckland NZ.", "trajectory_score": 5},
    {"email": "careers@duckbillhq.com", "company": "Duckbill", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Cloud cost management consultancy. San Francisco.", "trajectory_score": 5},
    {"email": "arif@digitalhealthstrategies.com", "company": "Digital Health Strategies", "person_name": "Arif", "role_mentioned": "Product Manager", "post_text": "Healthcare data and grateful patient platform. Remote US/Canada.", "trajectory_score": 5},
    {"email": "shane.vierra@vestwell.com", "company": "Vestwell", "person_name": "Shane Vierra", "role_mentioned": "Product Manager", "post_text": "Public API suite for retirement savings infrastructure. NYC, Austin, King of Prussia PA.", "trajectory_score": 6},
    {"email": "alexander@hatchet.run", "company": "Hatchet", "person_name": "Alexander", "role_mentioned": "Product Manager", "post_text": "Open-source platform for running background jobs at scale. NYC or remote.", "trajectory_score": 7},
    {"email": "jobs@multiply.cloud", "company": "Multiply", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Repricing software for online sellers across 130+ marketplaces. Mauritius onsite.", "trajectory_score": 5},
    {"email": "jcody@campusoptics.com", "company": "CampusOptics", "person_name": "J. Cody", "role_mentioned": "Product Manager", "post_text": "Environmental health and safety platform for universities. Austin TX.", "trajectory_score": 5},
    {"email": "chris@green-triangle.com", "company": "GreenTriangle", "person_name": "Chris", "role_mentioned": "Product Manager", "post_text": "Crop insurance platform using satellite imagery and ML. Remote EU only.", "trajectory_score": 6},
    {"email": "samuel@oneleet.com", "company": "Oneleet", "person_name": "Samuel", "role_mentioned": "Product Manager", "post_text": "Cybersecurity compliance automation platform. Remote US/NATO.", "trajectory_score": 7},
    {"email": "info@mousemux.com", "company": "MouseMux", "person_name": "Hiring Team", "role_mentioned": "Product Manager", "post_text": "Windows tool enabling multiple users/cursors on one desktop. Remote EU.", "trajectory_score": 4},
    {"email": "matthew@postr.com", "company": "Postr", "person_name": "Matthew", "role_mentioned": "Product Manager", "post_text": "Messaging platform. Remote US.", "trajectory_score": 5},
    {"email": "kevin.oconnor@archive.org", "company": "Internet Archive", "person_name": "Kevin O'Connor", "role_mentioned": "Product Manager", "post_text": "Operates datacenters and global data infrastructure for digital library. SF onsite.", "trajectory_score": 6},
]


def compose_cold_pm_email(target):
    company = target.get("company", "your company")
    person = target.get("person_name", "Hiring Team")
    post_text = target.get("post_text", "").lower()
    score = target.get("trajectory_score", 5)

    first_name = person.split()[0] if person and person not in ("Hiring Team", "Founders") else None
    greeting = f"Hi {first_name}," if first_name else f"Hi {company} team,"

    leadership = score >= 8

    if any(w in post_text for w in ["ai", "ml", "llm", "intelligence", "model", "agent", "deepfake", "copilot", "autonomous"]):
        opener = f"I saw {company} on Hacker News and the AI-first approach resonated. I've shipped AI products to 10M+ users at Motilal Oswal — an AI recommendation engine, a CDP with ML-based segmentation, and a cross-border trading platform."
    elif any(w in post_text for w in ["fintech", "finance", "payment", "banking", "trading", "insurance", "credit"]):
        opener = f"Noticed {company} on HN — 7+ years in fintech products here. Built a cross-border trading platform at Motilal Oswal and embedded insurance at Riskcovry (live on Ola and Flipkart)."
    elif any(w in post_text for w in ["health", "medical", "clinical", "patient", "care", "healthcare"]):
        opener = f"Saw {company} on Hacker News. I've navigated heavily regulated product environments (SEBI, RBI, FEMA) while building for 10M+ users. Regulated domains need the same muscle."
    elif any(w in post_text for w in ["robot", "hardware", "sensor", "drone", "autonomy"]):
        opener = f"Saw {company} on HN. I've shipped complex technical products spanning hardware-software integrations — trading terminals, cross-border payment systems at Motilal Oswal for 10M+ users."
    elif any(w in post_text for w in ["data", "analytics", "pipeline", "platform", "infrastructure"]):
        opener = f"Noticed {company} on HN. I built a CDP at Motilal Oswal unifying identities across 5 business lines and 10M+ users. Data products that drive decisions are my thing."
    elif any(w in post_text for w in ["b2b", "enterprise", "saas", "api", "sdk", "supply chain"]):
        opener = f"Noticed {company} on HN. I've built B2B API platforms at scale — embedded insurance for Ola, Flipkart, IndusInd Bank at Riskcovry, and enterprise data products at Motilal Oswal."
    elif any(w in post_text for w in ["security", "defense", "compliance", "identity"]):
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

    targets = [t for t in HN_TARGETS_3 if t["email"] not in already_sent]
    print(f"Batch 3 targets: {len(targets)} (filtered {len(HN_TARGETS_3) - len(targets)} dupes)")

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
            print(f"[{sent:3d}] SENT -> {email_addr:45s} | {company}")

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
