"""
Tiered email composition system.

Tier 1 (score 9-10): Deep research prompt, hand-level personalization, specific portfolio links
Tier 2 (score 7-8):  Strong template with company-specific hooks from research
Tier 3 (score 5-6):  Clean template with role/company name swap

Each tier gets a different Claude prompt with different depth expectations.
Claude Code composes the actual emails using these prompts.
"""

import json
import logging
import os

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

SIGNATURE_VP = """Rishabh Balabomma
VP of Product | Currently at Motilal Oswal Financial Services

LinkedIn: https://www.linkedin.com/in/brishabhrao/
Portfolio: https://boredfolio.com/
GitHub: https://github.com/balabommablock-cpu/

Full disclosure: this email was sent by a Claude automation I built to reach out to potentially cool folks hiring in the domain. The interest is real, the outreach is just... efficient."""

SIGNATURE_SPM = """Rishabh Balabomma
Senior Product Manager | Currently at Motilal Oswal Financial Services

LinkedIn: https://www.linkedin.com/in/brishabhrao/
Portfolio: https://boredfolio.com/
GitHub: https://github.com/balabommablock-cpu/

Full disclosure: this email was sent by a Claude automation I built to reach out to potentially cool folks hiring in the domain. The interest is real, the outreach is just... efficient."""

LEADERSHIP_KEYWORDS = [
    "head", "director", "vp", "vice president", "lead", "chief",
    "principal", "group pm", "staff",
]

# Portfolio links to include based on company type
PORTFOLIO_LINKS = {
    "ai_product": {
        "text": "I built an AI recommendation engine at Motilal Oswal and this job pipeline with Claude — here's the architecture: https://boredfolio.com/",
        "link": "https://boredfolio.com/",
    },
    "data_platform": {
        "text": "I built a CDP unifying 10M+ identities at Motilal Oswal. Architecture deep-dive: https://boredfolio.com/",
        "link": "https://boredfolio.com/",
    },
    "fintech": {
        "text": "Cross-border trading platform, embedded insurance at scale — portfolio: https://boredfolio.com/",
        "link": "https://boredfolio.com/",
    },
    "default": {
        "text": "Portfolio with case studies: https://boredfolio.com/",
        "link": "https://boredfolio.com/",
    },
}


def get_tier(trajectory_score: int) -> int:
    """Map trajectory score to outreach tier."""
    if trajectory_score >= 9:
        return 1
    elif trajectory_score >= 7:
        return 2
    else:
        return 3


def is_leadership(role: str) -> bool:
    role_lower = role.lower()
    return any(kw in role_lower for kw in LEADERSHIP_KEYWORDS)


# ══════════════════════════════════════════════════════════════════════════
# TIER 1: Deep personalization prompt for Claude Code
# ══════════════════════════════════════════════════════════════════════════

TIER_1_RESEARCH_PROMPT = """Research {company} deeply for a PM cold outreach email. Find:

1. What exactly does {company} build? What is their core product?
2. Recent news: funding rounds, product launches, partnerships (last 6 months)
3. Who is {person_name}? What's their background? (LinkedIn, Twitter, blog posts)
4. What specific PM challenges would this company face right now?
5. How does Rishabh's experience directly map to their problems?

Rishabh's background:
- VP Product at Motilal Oswal (7+ yrs): AI recommendation engine, CDP for 10M+ users, cross-border trading platform
- Built embedded insurance distribution at Riskcovry (Ola, Flipkart, IndusInd Bank)
- Writes Python, React/Next.js. Ships production code alongside engineering.
- Built this job outreach pipeline with Claude (AI-native product thinking in action)
- IIM Kozhikode EPGP MBA (ongoing)
- Aspires to work at frontier AI companies (Anthropic is the north star)

The email should:
- Open with something SPECIFIC about {company} that shows genuine research (not generic "I love what you're doing")
- Connect exactly ONE of Rishabh's achievements to a specific {company} problem
- Be concise (under 150 words body)
- Sound like a human who's genuinely interested, not a template
- End with a low-friction ask (15-min call)
- Role: {role}
"""

TIER_1_COMPOSE_PROMPT = """Write a cold outreach email from Rishabh Balabomma to {person_name} at {company} for the {role} role.

Research findings:
{research}

RULES:
- Subject line: specific and intriguing, not generic. Under 60 chars. No "Interested in" or "Application for"
- Opening: lead with something specific about THEIR company, not about yourself
- Body: ONE concrete connection between your experience and their specific challenge
- Include relevant portfolio link: {portfolio_link}
- Tone: confident, specific, slightly witty. Not desperate, not formal
- Under 150 words total body
- Sign off with the appropriate signature

{signature}
"""


# ══════════════════════════════════════════════════════════════════════════
# TIER 2: Strong template with company hooks
# ══════════════════════════════════════════════════════════════════════════

TIER_2_COMPOSE_PROMPT = """Write a cold outreach email from Rishabh Balabomma to {person_name} at {company} for the {role} role.

Company context: {post_text}

Rishabh's relevant experience:
- 7+ yrs shipping AI products and data platforms (10M+ users at Motilal Oswal)
- Built AI recommendation engine, CDP across 5 business lines, cross-border trading platform
- Embedded insurance at Riskcovry (Ola, Flipkart scale)
- Writes production Python, React/Next.js. Not just a PM who makes slides.
- Built this outreach pipeline with Claude — ships AI-native products

RULES:
- Subject: mention the role + one hook about your background. Under 60 chars
- Open with one sentence about what caught your eye about {company}
- ONE paragraph connecting your experience to their domain
- Under 120 words body
- End with "15-minute call" ask

{signature}
"""


# ══════════════════════════════════════════════════════════════════════════
# TIER 3: Clean template (no Claude needed, generated directly)
# ══════════════════════════════════════════════════════════════════════════

def compose_tier_3(target: dict) -> dict:
    """Generate a Tier 3 email directly without Claude. Clean template."""
    company = target.get("company", "your company")
    role = target.get("role_mentioned", "Product Manager")
    person = target.get("person_name", "Hiring Team")
    post_text = target.get("post_text", "").lower()
    leadership = is_leadership(role)

    first_name = person.split()[0] if person and person != "Hiring Team" else None
    greeting = f"Hi {first_name}," if first_name else f"Hi {company} team,"

    # Domain-aware opener
    if any(w in post_text for w in ["ai", "ml", "llm", "intelligence", "model"]):
        opener = f"I've shipped AI products to 10M+ users at Motilal Oswal — an AI recommendation engine, a CDP with ML-based segmentation, and a cross-border trading platform. {company}'s AI-first approach resonates."
    elif any(w in post_text for w in ["fintech", "finance", "payment", "banking", "trading"]):
        opener = f"7+ years building fintech products — cross-border trading at Motilal Oswal, embedded insurance at Riskcovry (live on Ola and Flipkart). {company}'s work is a strong match."
    elif any(w in post_text for w in ["health", "medical", "patient", "clinical"]):
        opener = f"I've navigated heavily regulated product environments (SEBI, RBI, FEMA) while building for 10M+ users. {company}'s healthcare domain needs the same regulatory muscle."
    elif any(w in post_text for w in ["b2b", "enterprise", "saas", "api", "platform"]):
        opener = f"I've built B2B API platforms at scale — embedded insurance for Ola, Flipkart, IndusInd Bank at Riskcovry, and enterprise data products at Motilal Oswal."
    else:
        opener = f"I've spent 7+ years shipping AI-driven products and data platforms to 10M+ users at Motilal Oswal. {company} caught my attention."

    if leadership:
        subject = f"{role} — 7 yrs AI + data products, VP at Motilal Oswal"
        sig = SIGNATURE_VP
    else:
        subject = f"{role} — AI PM, shipped to 10M+ users at Motilal Oswal"
        sig = SIGNATURE_SPM

    body = f"""{greeting}

{opener}

I bring product strategy and hands-on technical ability — I write production Python and React, run experiments, and have navigated complex multi-stakeholder environments. Resume attached.

Happy to do a 15-minute call if the profile looks interesting.

{sig}"""

    return {"subject": subject, "body": body}


# ══════════════════════════════════════════════════════════════════════════
# COMPOSE QUEUE BUILDER
# ══════════════════════════════════════════════════════════════════════════

def build_compose_queue(targets: list[dict]) -> dict:
    """
    Split targets by tier and prepare compose instructions.
    Returns dict with tier_1, tier_2, tier_3 lists.
    Tier 3 emails are composed immediately.
    Tier 1 and 2 need Claude Code to compose.
    """
    result = {
        "tier_1": [],  # Need deep research + Claude compose
        "tier_2": [],  # Need Claude compose with post context
        "tier_3": [],  # Already composed
        "tier_3_composed": [],  # Composed tier 3 emails ready to send
    }

    for t in targets:
        score = t.get("trajectory_score", t.get("domain_score", 5))
        tier = get_tier(score)
        leadership = is_leadership(t.get("role_mentioned", ""))

        if tier == 1:
            portfolio_type = "ai_product"
            post_lower = t.get("post_text", "").lower()
            if any(w in post_lower for w in ["data", "cdp", "analytics", "pipeline"]):
                portfolio_type = "data_platform"
            elif any(w in post_lower for w in ["fintech", "finance", "payment", "trading"]):
                portfolio_type = "fintech"

            t["compose_prompt"] = TIER_1_COMPOSE_PROMPT.format(
                company=t.get("company", ""),
                person_name=t.get("person_name", "Hiring Team"),
                role=t.get("role_mentioned", "Product Manager"),
                research="{research}",  # Placeholder — filled after research
                portfolio_link=PORTFOLIO_LINKS[portfolio_type]["text"],
                signature=SIGNATURE_VP if leadership else SIGNATURE_SPM,
            )
            t["research_prompt"] = TIER_1_RESEARCH_PROMPT.format(
                company=t.get("company", ""),
                person_name=t.get("person_name", "Hiring Team"),
                role=t.get("role_mentioned", "Product Manager"),
            )
            t["tier"] = 1
            result["tier_1"].append(t)

        elif tier == 2:
            t["compose_prompt"] = TIER_2_COMPOSE_PROMPT.format(
                company=t.get("company", ""),
                person_name=t.get("person_name", "Hiring Team"),
                role=t.get("role_mentioned", "Product Manager"),
                post_text=t.get("post_text", "")[:300],
                signature=SIGNATURE_VP if leadership else SIGNATURE_SPM,
            )
            t["tier"] = 2
            result["tier_2"].append(t)

        else:
            t["tier"] = 3
            draft = compose_tier_3(t)
            t["email_draft"] = draft
            result["tier_3"].append(t)
            result["tier_3_composed"].append(t)

    # Save queues
    os.makedirs(DATA_DIR, exist_ok=True)

    if result["tier_1"]:
        with open(os.path.join(DATA_DIR, "tier1_compose_queue.json"), "w") as f:
            json.dump(result["tier_1"], f, indent=2)

    if result["tier_2"]:
        with open(os.path.join(DATA_DIR, "tier2_compose_queue.json"), "w") as f:
            json.dump(result["tier_2"], f, indent=2)

    if result["tier_3_composed"]:
        with open(os.path.join(DATA_DIR, "tier3_composed.json"), "w") as f:
            json.dump(result["tier_3_composed"], f, indent=2)

    logger.info(
        f"Compose queue: {len(result['tier_1'])} Tier 1 (deep research), "
        f"{len(result['tier_2'])} Tier 2 (company hooks), "
        f"{len(result['tier_3'])} Tier 3 (template, already composed)"
    )

    return result
