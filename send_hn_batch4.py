"""
HN Batch 4: July, August, September 2025 threads.
189 emails from agent research. Cold PM outreach.
"""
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

# Skip generic/personal gmail addresses, non-company emails, and irrelevant ones
SKIP_EMAILS = {
    "alexyskoutnev@gmail.com", "CarterJamisonLLC@gmail.com", "chirptravel@gmail.com",
    "tomodonnell013@gmail.com", "nebulaexchangejobs@gmail.com", "mrcontent07@yandex.com",
    "bayonle.afolabi@hire1.email", "jared@ycombinator.com", "john.m.nelson@chase.com",
    "mgmt@aletheiatalent.group", "hn-sales-rfp@ptown.tech", "hr@nexbiolabs.com",
    "jana.zeniskova@eli-beams.eu", "vojtech.gaman@eli-beams.eu", "matt.deangelo1@vivint.com",
    "jane.huang@fmr.com", "josue.padilla@thredup.com", "jakob.hoppermann@abbvie.com",
    "zfs-hire@klarasystems.com", "contact@webupsolutions.de", "francisco.pacheco@replai.io",
    "mardariya@gmail.com", "franciseni722@gmail.com",
}

HN_TARGETS_4 = [
    # AI-first companies (highest trajectory)
    {"email": "d@krea.ai", "company": "Krea AI", "person_name": "Hiring Team", "post_text": "AI creative tools. Distributed systems and data engineers, SF onsite.", "trajectory_score": 9},
    {"email": "ian@cassidyai.com", "company": "Cassidy", "person_name": "Ian", "post_text": "AI platform for enterprise. Full stack SWE, NYC onsite, Series A.", "trajectory_score": 9},
    {"email": "jobs@falconer.ai", "company": "Falconer", "person_name": "Hiring Team", "post_text": "AI founding team. Infrastructure and early-career engineers.", "trajectory_score": 9},
    {"email": "jobs@polarsky.ai", "company": "Polar Sky", "person_name": "Hiring Team", "post_text": "Founding AI Lead. Bay Area and Seattle.", "trajectory_score": 9},
    {"email": "jonas@getnexus.ai", "company": "Nexus Intelligence", "person_name": "Jonas", "post_text": "AI intelligence platform. SF onsite/hybrid.", "trajectory_score": 9},
    {"email": "stefan@superglue.ai", "company": "Superglue", "person_name": "Stefan", "post_text": "AI founding engineer. Munich onsite. YC W25.", "trajectory_score": 9},
    {"email": "wilson@creativemode.net", "company": "CreativeMode", "person_name": "Wilson", "post_text": "Creative AI platform. SF onsite. YC S24.", "trajectory_score": 9},
    {"email": "richard@proveai.com", "company": "Prove AI", "person_name": "Richard", "post_text": "AI management platform. Fully remote.", "trajectory_score": 8},
    {"email": "hello@deepfilm.ai", "company": "Deep Film", "person_name": "Hiring Team", "post_text": "AI/ML for film. Senior founding AI/ML engineer, SF hybrid.", "trajectory_score": 8},
    {"email": "hello@hellas.ai", "company": "Hellas AI", "person_name": "Hiring Team", "post_text": "AI knowledge representation. Remote.", "trajectory_score": 8},
    {"email": "allison@hellobabs.ai", "company": "Babs", "person_name": "Allison", "post_text": "AI productivity. Founding engineer, SF/remote.", "trajectory_score": 8},
    {"email": "contact@zigment.ai", "company": "Zigment", "person_name": "Hiring Team", "post_text": "Conversational AI platform. Bangalore India onsite.", "trajectory_score": 8},
    {"email": "jeff.saul@carboncre.ai", "company": "Carbon AI", "person_name": "Jeff Saul", "post_text": "AI for carbon/climate. Founding engineer, remote US.", "trajectory_score": 8},
    {"email": "andres@comity.ai", "company": "Comity", "person_name": "Andres", "post_text": "AI platform software engineer. Hybrid NYC.", "trajectory_score": 8},
    {"email": "adarsh@lexoga.com", "company": "Lexoga", "person_name": "Adarsh", "post_text": "Open source AI software. Remote global.", "trajectory_score": 8},
    {"email": "saul@anterior.com", "company": "Anterior", "person_name": "Saul", "post_text": "Healthcare AI. NYC Midtown onsite.", "trajectory_score": 8},
    {"email": "matt@roundtable.ai", "company": "Roundtable", "person_name": "Matt", "post_text": "AI meeting platform. SF onsite.", "trajectory_score": 8},
    {"email": "sri@zenact.ai", "company": "Zenact AI", "person_name": "Sri", "post_text": "AI founding engineers and interns. Onsite.", "trajectory_score": 8},
    {"email": "scott@neuralwatt.com", "company": "Neuralwatt", "person_name": "Scott", "post_text": "AI for energy. Remote US.", "trajectory_score": 8},
    {"email": "hello@sarama.ai", "company": "Sarama", "person_name": "Hiring Team", "post_text": "AI startup. Onsite SF.", "trajectory_score": 8},
    {"email": "zach.pretzell@endeavorai.com", "company": "Endeavor AI", "person_name": "Zach Pretzell", "post_text": "AI for industrial manufacturing. Onsite SF.", "trajectory_score": 8},
    {"email": "recruiting@beaconai.co", "company": "Beacon AI", "person_name": "Hiring Team", "post_text": "AI for aviation. San Carlos CA hybrid.", "trajectory_score": 8},
    {"email": "hello@coachcube.ai", "company": "Coachcube", "person_name": "Hiring Team", "post_text": "ML/CV engineering. AI coaching platform.", "trajectory_score": 8},
    {"email": "musthaq@composio.dev", "company": "Composio", "person_name": "Musthaq", "post_text": "Developer tools. Senior backend and product engineers.", "trajectory_score": 8},
    {"email": "jansen@loman.ai", "company": "Loman AI", "person_name": "Jansen", "post_text": "AI founding engineer. Austin TX hybrid. $175k-225k.", "trajectory_score": 8},
    {"email": "jack@literal-labs.ai", "company": "Literal Labs", "person_name": "Jack", "post_text": "AI lab. London/Newcastle, remote UK.", "trajectory_score": 8},
    {"email": "vignesh@buildrappo.com", "company": "Rappo", "person_name": "Vignesh", "post_text": "Applied AI engineer. Remote/onsite.", "trajectory_score": 8},
    {"email": "simon+hn@zoetro.pe", "company": "Zoetro.pe", "person_name": "Simon", "post_text": "AI technical staff. SF onsite/remote.", "trajectory_score": 8},
    {"email": "thomas@withradiance.com", "company": "Radiance", "person_name": "Thomas", "post_text": "AI founding full-stack engineer. Remote global.", "trajectory_score": 7},
    {"email": "jeanne@nexusgrid.ai", "company": "NexusGrid", "person_name": "Jeanne", "post_text": "Energy compliance software with AI.", "trajectory_score": 7},
    {"email": "chris@valandor.ai", "company": "Valandor AI", "person_name": "Chris", "post_text": "AI founding full-stack engineer. Remote.", "trajectory_score": 8},

    # Tech/dev tools companies
    {"email": "careers@promptfoo.dev", "company": "Promptfoo", "person_name": "Hiring Team", "post_text": "AI testing and security. Engineers, GTM and ops.", "trajectory_score": 9},
    {"email": "jobs@gentrace.ai", "company": "Gentrace", "person_name": "Hiring Team", "post_text": "AI testing platform. TypeScript + React, hybrid Brooklyn/SF.", "trajectory_score": 8},
    {"email": "sam@graphite.dev", "company": "Graphite", "person_name": "Sam", "post_text": "Code review platform for AI tools. NYC.", "trajectory_score": 8},
    {"email": "hello@getgalaxy.io", "company": "Galaxy", "person_name": "Hiring Team", "post_text": "Data platform — Cursor for SQL.", "trajectory_score": 8},
    {"email": "dan@rwx.com", "company": "RWX", "person_name": "Dan", "post_text": "Developer tools. Software engineer remote US. $175K-$250K.", "trajectory_score": 7},
    {"email": "konsti@stack-auth.com", "company": "Stack Auth", "person_name": "Konsti", "post_text": "Auth platform. Founding and design engineers, SF. YC S24.", "trajectory_score": 7},
    {"email": "connor.brim@coder.com", "company": "Coder", "person_name": "Connor Brim", "post_text": "Dev environments platform. Multiple roles.", "trajectory_score": 7},
    {"email": "nick@clerq.io", "company": "Clerq", "person_name": "Nick", "post_text": "Fintech platform. Senior/staff engineer, NYC.", "trajectory_score": 7},
    {"email": "jade@juniperplatform.com", "company": "Camber", "person_name": "Jade", "post_text": "Construction finance. Senior SWE. YC W21.", "trajectory_score": 6},
    {"email": "howdy@pave.dev", "company": "Pave", "person_name": "Hiring Team", "post_text": "Data science and backend. Remote US.", "trajectory_score": 7},
    {"email": "careers@estuary.dev", "company": "Estuary", "person_name": "Hiring Team", "post_text": "Real-time data integration. US remote.", "trajectory_score": 7},
    {"email": "jobs@fastapilabs.com", "company": "FastAPI Labs", "person_name": "Hiring Team", "post_text": "Design engineering. Remote.", "trajectory_score": 7},
    {"email": "stephen@sonix.ai", "company": "Sonix", "person_name": "Stephen", "post_text": "AI transcription. Senior full-stack, remote US.", "trajectory_score": 7},
    {"email": "phil@paradedb.com", "company": "ParadeDB", "person_name": "Phil", "post_text": "Postgres search extension. SF or remote.", "trajectory_score": 7},

    # Fintech/B2B
    {"email": "careers@impressionventures.com", "company": "Impression Ventures", "person_name": "Hiring Team", "post_text": "AI venture analyst. Fintech VC fund.", "trajectory_score": 7},
    {"email": "careers@axle.insure", "company": "Axle", "person_name": "Hiring Team", "post_text": "Insurance API backed by Google + YC.", "trajectory_score": 7},
    {"email": "brad@routefusion.com", "company": "Routefusion", "person_name": "Brad", "post_text": "Payment infrastructure. Staff software engineer.", "trajectory_score": 6},
    {"email": "karl@perpay.com", "company": "Perpay", "person_name": "Karl", "post_text": "Financial products. Philadelphia onsite.", "trajectory_score": 6},
    {"email": "careers@bondstudio.ai", "company": "Bond Studio AI", "person_name": "Hiring Team", "post_text": "AI for physical world. NYC or remote.", "trajectory_score": 8},

    # Health/biotech
    {"email": "mike.hauschild@layerhealth.com", "company": "Layer Health", "person_name": "Mike Hauschild", "post_text": "Healthcare AI platform.", "trajectory_score": 7},
    {"email": "n@kyra.health", "company": "Kyra Health", "person_name": "Hiring Team", "post_text": "Mental health AI. Python/TypeScript, remote USA.", "trajectory_score": 7},
    {"email": "rayyan@rogerhealthcare.com", "company": "Roger Healthcare", "person_name": "Rayyan", "post_text": "Healthcare platform. SF onsite/hybrid/remote.", "trajectory_score": 6},
    {"email": "andrea@pressplay.health", "company": "Play Health", "person_name": "Andrea", "post_text": "Health tech. Founding designer, Boulder CO/remote.", "trajectory_score": 6},
    {"email": "kwu@billiontoone.com", "company": "BillionToOne", "person_name": "K. Wu", "post_text": "Biotech. Menlo Park hybrid. YC S17.", "trajectory_score": 6},
    {"email": "hiring@cionic.com", "company": "CIONIC", "person_name": "Hiring Team", "post_text": "Wearable neuro tech. Senior SWE, remote US.", "trajectory_score": 7},

    # Security
    {"email": "career@threatmark.com", "company": "ThreatMark", "person_name": "Hiring Team", "post_text": "Security/ML platform. Remote or Brno Czech Republic.", "trajectory_score": 7},
    {"email": "rob.banagale@eclypsium.com", "company": "Eclypsium", "person_name": "Rob Banagale", "post_text": "Firmware security platform. Portland/Argentina.", "trajectory_score": 7},
    {"email": "jobs@chainsecurity.com", "company": "ChainSecurity", "person_name": "Hiring Team", "post_text": "Blockchain security engineering. Hybrid/remote.", "trajectory_score": 7},
    {"email": "swaroop@oryo.io", "company": "Oryo", "person_name": "Swaroop", "post_text": "GenAI security and agentic AI risk. Remote US.", "trajectory_score": 9},

    # Other tech
    {"email": "jobs@thatch.ai", "company": "Thatch", "person_name": "Hiring Team", "post_text": "AI health benefits. Remote US, SWE full-stack.", "trajectory_score": 7},
    {"email": "ryan@salesjack.com", "company": "SalesJack", "person_name": "Ryan", "post_text": "AI sales platform. Founding engineer, remote US/Canada. $200K.", "trajectory_score": 8},
    {"email": "ned@greatquestion.co", "company": "Great Question", "person_name": "Ned", "post_text": "Research platform. Director of engineering, remote USA/Canada.", "trajectory_score": 6},
    {"email": "ian@pairtu.com", "company": "Pairtu", "person_name": "Ian", "post_text": "Tech platform. SF or remote US, Series A.", "trajectory_score": 6},
    {"email": "parris@joinkove.com", "company": "Kove", "person_name": "Parris", "post_text": "Mobile tech. Founding mobile engineer, remote US/NYC.", "trajectory_score": 6},
    {"email": "kunal@usefaction.com", "company": "Faction", "person_name": "Kunal", "post_text": "Founding engineers. Onsite SF, visa sponsor.", "trajectory_score": 7},
    {"email": "careers@solitudelabs.com", "company": "Solitude Labs", "person_name": "Hiring Team", "post_text": "Founding engineer Rust. Onsite Miami.", "trajectory_score": 7},
    {"email": "team@pocketflows.com", "company": "Pocketflows", "person_name": "Hiring Team", "post_text": "Founding engineer. SF onsite. $170k-225k.", "trajectory_score": 7},
    {"email": "careers@thoreonresearchai.com", "company": "Thoreon Research AI", "person_name": "Hiring Team", "post_text": "AI research founding engineer. Remote US.", "trajectory_score": 8},
    {"email": "alex@zeven.ai", "company": "Zeven", "person_name": "Alex", "post_text": "AI backend development. Onsite Zurich.", "trajectory_score": 8},
    {"email": "lukasz@trypango.ai", "company": "Pango", "person_name": "Lukasz", "post_text": "Agentic OS for e-commerce. Stockholm hybrid.", "trajectory_score": 8},
    {"email": "jobs@pex.com", "company": "Pex", "person_name": "Hiring Team", "post_text": "Content identification platform. US.", "trajectory_score": 6},
    {"email": "jobs@reveredefense.co", "company": "Revere Defense", "person_name": "Hiring Team", "post_text": "Autonomous networks for defense. SF.", "trajectory_score": 7},
    {"email": "engineering.recruiting@clio.com", "company": "Clio", "person_name": "Hiring Team", "post_text": "Legal tech platform. Remote Canada.", "trajectory_score": 7},
    {"email": "julia@osohq.com", "company": "Oso", "person_name": "Julia", "post_text": "Authorization platform. Multiple roles, NYC onsite.", "trajectory_score": 7},
    {"email": "justin@strongdm.com", "company": "StrongDM", "person_name": "Justin", "post_text": "AI agent engineer. SF Bay Area.", "trajectory_score": 8},
    {"email": "andrey+hiring@bubblehouse.com", "company": "Bubblehouse", "person_name": "Andrey", "post_text": "Principal engineer. Fully remote. $200-250k.", "trajectory_score": 6},
    {"email": "jeff@fairwaterlabs.com", "company": "Fairwater Labs", "person_name": "Jeff", "post_text": "AI content. Founding engineer.", "trajectory_score": 7},
    {"email": "hn@joinshop.co", "company": "JoinShop", "person_name": "Hiring Team", "post_text": "GO/VUE platform. Remote.", "trajectory_score": 5},
    {"email": "eng-jobs@swayable.com", "company": "Swayable", "person_name": "Hiring Team", "post_text": "Media measurement. SF/NY/remote.", "trajectory_score": 6},
    {"email": "elijah@apolloagriculture.com", "company": "Apollo Agriculture", "person_name": "Elijah", "post_text": "AgTech. Full stack engineer, Amsterdam.", "trajectory_score": 6},
    {"email": "berend@attendi.nl", "company": "Attendi", "person_name": "Berend", "post_text": "ML platform engineering. Amsterdam hybrid.", "trajectory_score": 7},
    {"email": "rvandergugten@deeploy.ml", "company": "Deeploy", "person_name": "R. Van der Gugten", "post_text": "ML deployment platform. Full-stack, hybrid Utrecht.", "trajectory_score": 8},
    {"email": "dmitrii.sergeev@n26.com", "company": "N26", "person_name": "Dmitrii Sergeev", "post_text": "Digital bank. SRE/backend, Berlin/Barcelona/Vienna.", "trajectory_score": 7},
    {"email": "timo@moreoptimal.com", "company": "More Optimal", "person_name": "Timo", "post_text": "Software/R&D engineering. Netherlands hybrid.", "trajectory_score": 6},
    {"email": "adrian@kadoa.com", "company": "Kadoa", "person_name": "Adrian", "post_text": "AI-powered web scraping. Remote.", "trajectory_score": 8},
    {"email": "sara.ibraimoska@p2p.org", "company": "P2P.org", "person_name": "Sara", "post_text": "Institutional staking. Remote global.", "trajectory_score": 6},
    {"email": "david@lifepowr.io", "company": "LIFEPOWR", "person_name": "David", "post_text": "Energy tech. Antwerp Belgium, remote Europe.", "trajectory_score": 5},
    {"email": "gianni@onepool.io", "company": "OnePool", "person_name": "Gianni", "post_text": "Founding CTO. Valencia Spain.", "trajectory_score": 5},
    {"email": "hn@queueco.com", "company": "Queueco", "person_name": "Hiring Team", "post_text": "HFT platform. London UK onsite.", "trajectory_score": 6},
    {"email": "lane@boot.dev", "company": "Boot.dev", "person_name": "Lane", "post_text": "Coding education platform. Remote.", "trajectory_score": 6},
    {"email": "jayanth@riverline.ai", "company": "Riverline", "person_name": "Jayanth", "post_text": "AI full-stack engineers. Bangalore India onsite.", "trajectory_score": 8},
    {"email": "chris@hopkins.pe", "company": "Hopkins PE", "person_name": "Chris", "post_text": "Forward-deployed engineer. Remote US/UK.", "trajectory_score": 6},
    {"email": "contact@howie.systems", "company": "Howie Systems", "person_name": "Hiring Team", "post_text": "Full-stack AI engineer. Vienna Austria onsite.", "trajectory_score": 7},
    {"email": "gray@netail.ai", "company": "Profitmind", "person_name": "Gray", "post_text": "AI training datasets for ecommerce. Remote/Pittsburgh.", "trajectory_score": 8},
    {"email": "william@gogograndparent.com", "company": "GoGoGrandparent", "person_name": "William", "post_text": "Elder care tech. Fully remote. YC S16.", "trajectory_score": 6},
    {"email": "kjackson@rabbet.com", "company": "Rabbet", "person_name": "K. Jackson", "post_text": "Construction finance. Senior SWE. Remote. YC S17.", "trajectory_score": 6},
    {"email": "kyle@stoke.com", "company": "Stoke", "person_name": "Kyle", "post_text": "Early-stage startup. Bellevue WA onsite hybrid.", "trajectory_score": 6},
    {"email": "engineering@sweptworks.com", "company": "Swept", "person_name": "Hiring Team", "post_text": "Senior backend Python. Remote.", "trajectory_score": 5},
    {"email": "daniel@digolution.net", "company": "Digolution", "person_name": "Daniel", "post_text": "Developer. Remote US part-time.", "trajectory_score": 4},
    {"email": "hansottowirtz@bubbly-doo.com", "company": "BubblyDoo", "person_name": "Hans", "post_text": "Full-stack engineer. Onsite Antwerp.", "trajectory_score": 4},
    {"email": "hiring@provensoftware.com", "company": "Proven Software", "person_name": "Hiring Team", "post_text": "QA analyst. Remote US.", "trajectory_score": 4},
    {"email": "hn.remote.jobs@vdx.tv", "company": "VDX.tv", "person_name": "Hiring Team", "post_text": "Video advertising. Remote.", "trajectory_score": 5},
]


def compose_cold_pm_email(target):
    company = target.get("company", "your company")
    person = target.get("person_name", "Hiring Team")
    post_text = target.get("post_text", "").lower()
    score = target.get("trajectory_score", 5)

    first_name = person.split()[0] if person and person not in ("Hiring Team", "Founders") else None
    greeting = f"Hi {first_name}," if first_name else f"Hi {company} team,"
    leadership = score >= 8

    if any(w in post_text for w in ["ai", "ml", "llm", "intelligence", "model", "agent", "autonomous", "creative ai"]):
        opener = f"I saw {company} on Hacker News and the AI-first approach resonated. I've shipped AI products to 10M+ users at Motilal Oswal — an AI recommendation engine, a CDP with ML-based segmentation, and a cross-border trading platform."
    elif any(w in post_text for w in ["fintech", "finance", "payment", "banking", "trading", "insurance", "credit"]):
        opener = f"Noticed {company} on HN — 7+ years in fintech products here. Built a cross-border trading platform at Motilal Oswal and embedded insurance at Riskcovry (live on Ola and Flipkart)."
    elif any(w in post_text for w in ["health", "medical", "clinical", "patient", "care", "healthcare", "biotech", "neuro"]):
        opener = f"Saw {company} on Hacker News. I've navigated heavily regulated product environments (SEBI, RBI, FEMA) while building for 10M+ users. Regulated domains need the same muscle."
    elif any(w in post_text for w in ["security", "defense", "compliance", "firmware"]):
        opener = f"Saw {company} on HN. I've navigated regulated, security-sensitive domains — SEBI, RBI, FEMA compliance while building consumer products for 10M+ users at Motilal Oswal."
    elif any(w in post_text for w in ["data", "analytics", "pipeline", "platform", "infrastructure", "developer tools"]):
        opener = f"Noticed {company} on HN. I built a CDP at Motilal Oswal unifying identities across 5 business lines and 10M+ users. Data products that drive decisions are my thing."
    elif any(w in post_text for w in ["b2b", "enterprise", "saas", "api", "sdk"]):
        opener = f"Noticed {company} on HN. I've built B2B API platforms at scale — embedded insurance for Ola, Flipkart, IndusInd Bank at Riskcovry, and enterprise data products at Motilal Oswal."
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

    targets = [t for t in HN_TARGETS_4
               if t["email"] not in already_sent
               and t["email"] not in SKIP_EMAILS
               and t.get("trajectory_score", 0) >= 5]
    print(f"Batch 4 targets: {len(targets)} (filtered {len(HN_TARGETS_4) - len(targets)} dupes/skips)")

    if not targets:
        print("No new targets!")
        return

    targets.sort(key=lambda t: t.get("trajectory_score", 5), reverse=True)

    for t in targets:
        t["email_draft"] = compose_cold_pm_email(t)
        t["role_mentioned"] = "Product Manager"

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
