"""
ATS-friendly PDF resume generator for Rishabh Balabomma.
Dynamically swaps designation based on role type (leadership vs IC).
Uses reportlab for clean, parseable PDF output.
"""

import os
from datetime import datetime

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from .designation import get_current_title, get_designation, is_leadership_role

RESUME_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "resumes")

# ── Rishabh's full CV data ──────────────────────────────────────────────

CONTACT = {
    "name": "RISHABH BALABOMMA",
    "email": "rishabh.balabomma@gmail.com",
    "phone": "+91 9741267902",
    "linkedin": "LinkedIn",
    "linkedin_url": "https://www.linkedin.com/in/brishabhrao/",
    "github": "GitHub",
    "github_url": "https://github.com/balabommablock-cpu/",
    "portfolio": "boredfolio.com",
    "portfolio_url": "https://boredfolio.com/",
}

# Summary templates — {designation} and {title} get swapped
SUMMARY_LEADERSHIP = (
    "Product leader with 7+ years shipping AI-driven products, data platforms, "
    "and regulated digital experiences to 10M+ users across fintech, insurance, "
    "and mobility. Built an AI recommendation engine, a Customer Data Platform "
    "unifying identities across 5 business lines, a cross-border trading platform, "
    "and API-driven embedded distribution systems for enterprise partners including "
    "Ola, Flipkart, and IndusInd Bank. Deep experience in 0-to-1 product development, "
    "experimentation, cross-functional leadership, and navigating complex regulatory "
    "environments (RBI, SEBI, FEMA). Writes production code in Python, React/Next.js, "
    "and SQL. Manages a team of 5 PMs."
)

SUMMARY_IC = (
    "Senior product manager with 7+ years shipping AI-driven products, data platforms, "
    "and regulated digital experiences to 10M+ users across fintech, insurance, "
    "and mobility. Built an AI recommendation engine, a Customer Data Platform "
    "unifying identities across 5 business lines, a cross-border trading platform, "
    "and API-driven embedded distribution systems for enterprise partners including "
    "Ola, Flipkart, and IndusInd Bank. Deep experience in 0-to-1 product development, "
    "experimentation, cross-functional execution, and navigating complex regulatory "
    "environments (RBI, SEBI, FEMA). Writes production code in Python, React/Next.js, "
    "and SQL."
)

EXPERIENCE = [
    {
        "company": "Motilal Oswal Financial Services",
        "date": "Aug 2022 \u2013 Present",
        "title_leadership": "VP of Product, AI & Platform Initiatives | Team of 5 PMs",
        "title_ic": "Senior Product Manager, AI & Platform Initiatives | Team of 5 PMs",
        "bullets": [
            (
                "<b>AI Recommendation Engine:</b> Shipped AI-driven portfolio recommendation "
                "engine ingesting client holdings, transaction history, and market signals to "
                "generate personalized suggestions. Owned model output design, data pipeline "
                "specifications, evaluation criteria, and end-to-end UX. Cut advisor preparation "
                "time by 40% and lifted product attach rates by 15%."
            ),
            (
                "<b>Customer Data Platform:</b> Built 0-to-1 Customer Data Platform unifying "
                "10M+ identities across 5 business lines (equities, mutual funds, commodities, "
                "insurance, lending). Defined data models, integration specifications, and "
                "ML-based segmentation that drove 18% engagement lift and 12% conversion improvement."
            ),
            (
                "<b>Cross-Border Trading Platform:</b> End-to-end launch of cross-border equities "
                "trading product connecting Indian retail clients to U.S. markets. Managed multi-party "
                "integrations across KYC providers, payment systems, and broker-dealer platforms while "
                "navigating SEBI, FEMA, and U.S. regulatory compliance. Achieved 32% KYC-to-funded "
                "conversion rate and \u20b9120Cr+ GMV in first 6 months."
            ),
            (
                "<b>Regulatory Compliance & Account Aggregator:</b> Digitized RBI-compliant Account "
                "Aggregator consent journeys across multiple financial institutions. Compressed "
                "turnaround from 3-4 days to same-day completion. Consent conversion improved by "
                "20 percentage points."
            ),
            (
                "<b>Digital Acquisition:</b> Migrated corporate web presence to Adobe Experience "
                "Manager. Doubled organic traffic and generated 50,000+ qualified leads/month "
                "through content personalization, analytics-driven optimization, and audience targeting."
            ),
            (
                "<b>AI Tooling & Experimentation:</b> Pioneered adoption of LLM-powered development "
                "tools (Claude Code CLI, AI-assisted prototyping) across the product org. Designed "
                "applied AI training for PMs on prompt engineering, agentic workflows, and AI-native "
                "product design. Grew experiment cadence from 3 to 12 per quarter."
            ),
        ],
    },
    {
        "company": "Riskcovry Insuretech",
        "date": "Mar 2021 \u2013 Jul 2022",
        "title_leadership": "Product-Led Growth Lead | Partners: Ola, Flipkart, IndusInd Bank",
        "title_ic": "Product-Led Growth Lead | Partners: Ola, Flipkart, IndusInd Bank",
        "bullets": [
            (
                "<b>Embedded Distribution & Partner Platform:</b> Designed and launched embedded "
                "insurance distribution platform enabling enterprise partners to offer products "
                "through API integrations within their own apps and workflows. Managed end-to-end "
                "partner lifecycle across product, engineering, compliance, and operations."
            ),
            (
                "<b>ML-Driven Product Optimization:</b> Integrated ML risk scoring into purchase "
                "flows. Improved cross-sell by 9%, shortened underwriting cycles, and drove 42% "
                "growth in gross written premium for key accounts."
            ),
            (
                "<b>Onboarding & Conversion:</b> Improved partner onboarding completion by 30% "
                "through data analysis, guided UX improvements, progressive profiling, and funnel "
                "optimization."
            ),
        ],
    },
    {
        "company": "Rapido Bike Taxi",
        "date": "Jan 2019 \u2013 Mar 2020",
        "title_leadership": "Campaign Specialist, Growth",
        "title_ic": "Campaign Specialist, Growth",
        "bullets": [
            (
                "Increased rides per user by 22% with gamified loyalty and referral programs across "
                "10 cities. Built RFM and behavioral cohort models using SQL for personalized "
                "campaign targeting at consumer scale."
            ),
        ],
    },
    {
        "company": "RedSeer Strategy Consultants",
        "date": "Feb 2018 \u2013 Sep 2018",
        "title_leadership": "Research Analyst",
        "title_ic": "Research Analyst",
        "bullets": [
            (
                "Co-authored quantitative industry reports on consumer internet and financial "
                "services markets. Designed go-to-market strategies for consumer brands expanding "
                "into Tier-2+ markets."
            ),
        ],
    },
]

EDUCATION = [
    {"school": "IIM Kozhikode", "degree": "EPGP MBA (ongoing)", "date": "2025 \u2013 2027"},
    {"school": "Bangalore University", "degree": "BBA", "date": "2014 \u2013 2017"},
]

PROJECTS = [
    (
        "<b>Boredfolio (boredfolio.com):</b> AI-native personal finance platform built solo "
        "with React, Next.js, and LLM APIs. Designed conversational intelligence layer over "
        "India's Account Aggregator infrastructure. Sole designer and developer."
    ),
    (
        "<b>Agentic WealthOps (GitHub):</b> Open-source repository documenting agentic workflow "
        "patterns for Indian wealth management: compliance automation, distribution intelligence, "
        "client lifecycle agents."
    ),
    (
        "<b>AI-for-PMs Workshop:</b> Co-designed applied AI training for product managers: "
        "prompt engineering, agentic development patterns, and LLM-native product design."
    ),
]

SKILLS = {
    "AI & Technical": (
        "Python, React/Next.js, SQL, LLM Application Design, Agentic Workflows, "
        "Prompt Engineering, API-first Architecture, ML-based Personalization, "
        "Data Platform Design"
    ),
    "Product": (
        "0-to-1 Product Development, Experimentation & A/B Testing, Funnel Optimization, "
        "Cross-functional Leadership, Go-to-Market Strategy, OKRs, Agile/Scrum"
    ),
    "Analytics": (
        "Mixpanel, Amplitude, GA4, CleverTap, Tableau, SQL-based experimentation and reporting"
    ),
    "Domain": (
        "Fintech, Wealth Management, Trading Platforms, Embedded Finance, Insurance, "
        "Regulatory Compliance (RBI, SEBI, FEMA), Account Aggregator, Cross-border "
        "Transactions, Partner/Platform Products"
    ),
}


# Domain-based bullet reordering for Motilal Oswal experience
# Indices reference EXPERIENCE[0]["bullets"]:
# 0: AI Recommendation Engine
# 1: Customer Data Platform
# 2: Cross-Border Trading Platform
# 3: Regulatory Compliance & Account Aggregator
# 4: Digital Acquisition
# 5: AI Tooling & Experimentation
DOMAIN_BULLET_ORDER = {
    "ai": [0, 5, 1, 2, 3, 4],
    "fintech": [2, 3, 0, 1, 4, 5],
    "data": [1, 0, 5, 2, 3, 4],
    "devtools": [5, 0, 1, 2, 3, 4],
    "health": [3, 1, 0, 2, 4, 5],
    "security": [3, 0, 1, 2, 4, 5],
    "b2b": [1, 2, 0, 3, 4, 5],
    "robotics": [0, 5, 1, 2, 3, 4],
    "edtech": [4, 1, 0, 5, 2, 3],
    "ecommerce": [4, 1, 2, 0, 3, 5],
}


def _build_styles():
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        "ResumeName", parent=styles["Title"],
        fontSize=16, fontName="Helvetica-Bold",
        alignment=TA_CENTER, spaceAfter=2, spaceBefore=0,
    ))
    styles.add(ParagraphStyle(
        "ContactLine", parent=styles["Normal"],
        fontSize=9, alignment=TA_CENTER, spaceAfter=4,
        fontName="Helvetica",
    ))
    styles.add(ParagraphStyle(
        "Summary", parent=styles["Normal"],
        fontSize=9.5, alignment=TA_JUSTIFY, spaceAfter=6,
        fontName="Helvetica", leading=12,
    ))
    styles.add(ParagraphStyle(
        "SectionHeader", parent=styles["Heading2"],
        fontSize=11, fontName="Helvetica-Bold",
        spaceBefore=8, spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        "CompanyLine", parent=styles["Normal"],
        fontSize=10, fontName="Helvetica-Bold",
        spaceBefore=4, spaceAfter=0,
    ))
    styles.add(ParagraphStyle(
        "RoleLine", parent=styles["Normal"],
        fontSize=9, fontName="Helvetica-Oblique",
        spaceAfter=2,
    ))
    styles.add(ParagraphStyle(
        "ResumeBullet", parent=styles["Normal"],
        fontSize=9, fontName="Helvetica",
        leftIndent=18, bulletIndent=6, spaceAfter=2,
        leading=11.5, alignment=TA_JUSTIFY,
    ))
    styles.add(ParagraphStyle(
        "EduLine", parent=styles["Normal"],
        fontSize=9.5, fontName="Helvetica", spaceAfter=1,
    ))
    styles.add(ParagraphStyle(
        "SkillLine", parent=styles["Normal"],
        fontSize=9, fontName="Helvetica", spaceAfter=2,
        leading=11, alignment=TA_LEFT,
    ))
    return styles


def generate_resume(role_title: str, company: str = "", research: dict = None, domain: str = "") -> str:
    """
    Generate an ATS-friendly PDF resume tailored for the given role.
    Returns the file path to the generated PDF.
    """
    os.makedirs(RESUME_DIR, exist_ok=True)

    leadership = is_leadership_role(role_title)
    designation = get_designation(role_title)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_company = "".join(c if c.isalnum() or c in " _-" else "" for c in company).strip().replace(" ", "_")
    filename = f"Rishabh_Balabomma_{safe_company}_{timestamp}.pdf"
    filepath = os.path.join(RESUME_DIR, filename)

    styles = _build_styles()
    doc = SimpleDocTemplate(
        filepath, pagesize=letter,
        topMargin=0.5 * inch, bottomMargin=0.5 * inch,
        leftMargin=0.65 * inch, rightMargin=0.65 * inch,
    )

    story = []

    # ── Name ──
    story.append(Paragraph(CONTACT["name"], styles["ResumeName"]))

    # ── Contact line ──
    contact_parts = [
        CONTACT["email"],
        CONTACT["phone"],
        f'<a href="{CONTACT["linkedin_url"]}" color="blue">{CONTACT["linkedin"]}</a>',
        f'<a href="{CONTACT["github_url"]}" color="blue">{CONTACT["github"]}</a>',
        f'<a href="{CONTACT["portfolio_url"]}" color="blue">{CONTACT["portfolio"]}</a>',
    ]
    story.append(Paragraph(" | ".join(contact_parts), styles["ContactLine"]))
    story.append(Spacer(1, 4))

    # ── Summary ──
    summary = SUMMARY_LEADERSHIP if leadership else SUMMARY_IC
    story.append(Paragraph(summary, styles["Summary"]))

    # ── Experience ──
    story.append(Paragraph("EXPERIENCE", styles["SectionHeader"]))
    story.append(HRFlowable(width="100%", thickness=0.5, color="black", spaceAfter=4))

    for job in EXPERIENCE:
        # Company + date on same line
        story.append(Paragraph(
            f'{job["company"]}<spacer length="200"/>{job["date"]}',
            styles["CompanyLine"],
        ))

        title_key = "title_leadership" if leadership else "title_ic"
        story.append(Paragraph(job[title_key], styles["RoleLine"]))

        # Reorder bullets based on target company domain
        bullets = job["bullets"]
        if domain and job["company"] == "Motilal Oswal Financial Services":
            order = DOMAIN_BULLET_ORDER.get(domain)
            if order:
                bullets = [job["bullets"][i] for i in order if i < len(job["bullets"])]

        for bullet in bullets:
            story.append(Paragraph(f"\u2022 {bullet}", styles["ResumeBullet"]))

    # ── Education ──
    story.append(Paragraph("EDUCATION", styles["SectionHeader"]))
    story.append(HRFlowable(width="100%", thickness=0.5, color="black", spaceAfter=4))

    for edu in EDUCATION:
        story.append(Paragraph(
            f'<b>{edu["school"]}</b> | {edu["degree"]}<spacer length="150"/>{edu["date"]}',
            styles["EduLine"],
        ))

    # ── Projects ──
    story.append(Paragraph("PROJECTS & OPEN SOURCE", styles["SectionHeader"]))
    story.append(HRFlowable(width="100%", thickness=0.5, color="black", spaceAfter=4))

    for project in PROJECTS:
        story.append(Paragraph(f"\u2022 {project}", styles["ResumeBullet"]))

    # ── Skills ──
    story.append(Paragraph("SKILLS", styles["SectionHeader"]))
    story.append(HRFlowable(width="100%", thickness=0.5, color="black", spaceAfter=4))

    for category, skills in SKILLS.items():
        story.append(Paragraph(f"<b>{category}:</b> {skills}", styles["SkillLine"]))

    doc.build(story)
    return filepath
