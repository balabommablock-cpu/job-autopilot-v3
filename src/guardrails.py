"""
Guardrails for Job Autopilot v3.

Filters targets by role qualification and AI-company relevance.
Optimized for Rishabh's career trajectory: PM roles at AI companies → Anthropic.

Three output buckets:
  1. qualified    — PM role + has email → auto-compose and send
  2. manual_apply — PM role but no email (says "apply on website" / "DM me") → save for manual follow-up
  3. rejected     — wrong role (engineering, design, sales, etc.) → skip entirely
"""

import re
import json
import os
import logging

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
MANUAL_APPLY_PATH = os.path.join(BASE_DIR, "data", "manual_apply.json")


# ══════════════════════════════════════════════════════════════════════════
# ROLE QUALIFICATION
# ══════════════════════════════════════════════════════════════════════════
# Rishabh is a PM. ONLY PM and GTM roles qualify.
# Hard reject: Founding Engineer, Product Engineer, all pure engineering.

QUALIFIED_ROLE_PATTERNS = [
    # ── Product Management (all levels) ──
    r"product\s*manager",
    r"\bpm\b(?!.*engineer)",          # "PM" but not "PM Engineer"
    r"senior\s*(?:product\s*manager|pm\b)",
    r"staff\s*(?:product\s*manager|pm\b)",
    r"group\s*(?:product\s*manager|pm\b)",
    r"principal\s*(?:product\s*manager|pm\b)",
    r"associate\s*(?:product\s*manager|pm\b)",
    r"head\s*of\s*product",
    r"vp\s*(?:of\s*)?product",
    r"vice\s*president.*product",
    r"director\s*(?:of\s*)?product",
    r"chief\s*product",
    r"product\s*lead",
    r"product\s*head",
    r"product\s*director",
    r"product\s*owner",
    r"product\s*strategy",
    r"product\s*operations",
    # ── Technical PM ──
    r"technical\s*product\s*manager",
    r"technical\s*pm\b",
    r"platform\s*(?:product\s*manager|pm\b)",
    r"ai\s*product\s*manager",
    r"data\s*product\s*manager",
    # ── Growth PM ──
    r"growth\s*(?:product\s*)?manager",
    r"growth\s*pm\b",
    r"growth\s*lead",
    r"product.?led\s*growth",
    # ── GTM roles ──
    r"gtm\s*(?:lead|manager|director|head)",
    r"go[\s-]*to[\s-]*market",
    r"product\s*marketing\s*(?:manager|lead|director|head)",
    # ── Strategy ──
    r"product\s*strategy",
    r"business\s*(?:strategy|development).*product",
    r"chief\s*of\s*staff.*product",
]

# Hard reject — these NEVER qualify, even if "product" appears nearby
HARD_REJECT_PATTERNS = [
    # Engineering roles (all types)
    r"software\s*engineer",
    r"backend\s*engineer",
    r"frontend\s*engineer",
    r"fullstack\s*engineer",
    r"full[\s-]*stack\s*engineer",
    r"data\s*engineer",
    r"ml\s*engineer",
    r"machine\s*learning\s*engineer",
    r"ai\s*engineer",
    r"devops\s*engineer",
    r"platform\s*engineer",
    r"infrastructure\s*engineer",
    r"site\s*reliability",
    r"\bsre\b",
    r"\bswe\b",
    r"quant\s*developer",
    r"web\s*scraping",
    r"robotics",
    r"embedded\s*engineer",
    r"systems\s*engineer",
    r"devrel",
    r"developer\s*(?:relations|advocate|experience)",
    r"(?:python|java|go|rust|ruby|php|node|web|mobile)\s*developer",
    r"lead\s*(?:python|java|go|rust|ruby|php|node|web|mobile)\s*developer",
    r"senior\s*developer",
    r"lead\s*developer",
    # Explicitly excluded per user instruction
    r"founding\s*engineer",
    r"product\s*engineer",
    r"founding.*engineer",
    # Design
    r"ux\s*designer",
    r"ui\s*designer",
    r"graphic\s*designer",
    r"product\s*designer",
    # Pure Sales
    r"account\s*executive",
    r"sales\s*(?:rep|representative|development|manager)",
    r"\bsdr\b",
    r"\bbdr\b",
    r"sales\s*engineer",
    # Research / Science
    r"research\s*scientist",
    r"research\s*engineer",
    # Ops / Support
    r"customer\s*support",
    r"customer\s*success",
    r"operations\s*(?:manager|analyst|associate)",
    # Other non-PM
    r"(?:senior\s*)?(?:staff\s*)?(?:principal\s*)?(?:lead\s*)?(?:backend|frontend|fullstack|data|ml|ai|devops|platform|infra)",
]

# Signals in post text that the job says "apply on our website" / "DM me"
MANUAL_APPLY_SIGNALS = [
    r"apply\s*(?:at|on|via|through)\s*(?:our|the)?\s*(?:website|careers?\s*page|job\s*board)",
    r"(?:check|see|visit)\s*(?:our|the)?\s*(?:website|careers?\s*page|job\s*board|jobs?\s*page)",
    r"dm\s*(?:me|us)",
    r"send\s*(?:me|us)\s*a\s*dm",
    r"apply\s*(?:here|link|at)\s*:",
    r"careers?\..*\.(?:com|io|ai|org)",
    r"jobs?\..*\.(?:com|io|ai|org)",
    r"lever\.co",
    r"greenhouse\.io",
    r"ashbyhq\.com",
    r"workable\.com",
    r"recruitee\.com",
]


def is_role_qualified(role_title: str, post_text: str = "") -> tuple[bool, str]:
    """
    Check if role is a PM/GTM role Rishabh should apply to.
    Returns (qualified: bool, reason: str).
    """
    role_lower = role_title.lower().strip()

    # Hard reject first — no exceptions
    for pattern in HARD_REJECT_PATTERNS:
        if re.search(pattern, role_lower):
            return False, f"Hard reject: '{role_title}'"

    # Check qualified patterns
    for pattern in QUALIFIED_ROLE_PATTERNS:
        if re.search(pattern, role_lower):
            return True, f"Qualified PM/GTM role: '{role_title}'"

    # If role contains "product" loosely but didn't match above, check more
    eng_words = ["engineer", "designer", "developer", "swe", "sde"]
    if "product" in role_lower and not any(w in role_lower for w in eng_words):
        return True, f"Contains 'product' (non-eng): '{role_title}'"

    return False, f"Doesn't match PM/GTM patterns: '{role_title}'"


def has_manual_apply_signal(post_text: str) -> bool:
    """Check if the post says to apply via website/DM instead of email."""
    text_lower = post_text.lower()
    for pattern in MANUAL_APPLY_SIGNALS:
        if re.search(pattern, text_lower):
            return True
    return False


# ══════════════════════════════════════════════════════════════════════════
# COMPANY RELEVANCE — ANTHROPIC TRAJECTORY
# ══════════════════════════════════════════════════════════════════════════
# The question: "Would this role on Rishabh's resume make Anthropic say yes?"
#
# Tier 1 (10): Frontier AI labs themselves
# Tier 2 (9):  AI-native companies building core AI products / infrastructure
# Tier 3 (8):  Developer tools, API platforms, AI safety, AI research orgs
# Tier 4 (7):  Strong tech companies using AI as core differentiator
# Tier 5 (6):  B2B SaaS, data platforms, growth-stage tech
# Tier 6 (5):  Consumer tech, marketplace, everything else
#
# BFSI/fintech is NOT prioritized — it's his background, not his goal.

TIER_1_COMPANIES = [
    "anthropic", "openai", "google deepmind", "deepmind", "meta ai", "fair",
    "microsoft research", "cohere", "mistral", "inflection", "adept",
    "character ai", "xai", "stability ai", "midjourney",
]

TIER_2_KEYWORDS = [
    "large language model", "llm", "foundation model", "generative ai",
    "ai safety", "ai alignment", "ai infrastructure", "ai platform",
    "model training", "model serving", "ai agent", "agentic",
    "ai reasoning", "transformer", "rlhf", "constitutional ai",
    "ai developer tools", "ai api", "ai sdk",
]

TIER_3_KEYWORDS = [
    "developer tool", "dev tool", "api platform", "developer platform",
    "open source", "ai research", "machine learning platform",
    "ml ops", "mlops", "data infrastructure", "vector database",
    "ai native", "ai-native", "ai first", "ai-first",
    "ai startup", "ai company",
]

TIER_4_KEYWORDS = [
    "saas", "b2b", "enterprise", "cloud", "platform",
    "automation", "workflow", "intelligence",
    "analytics", "data platform", "series a", "series b",
    "yc", "y combinator",
]


def score_anthropic_trajectory(company: str, role: str, post_text: str) -> int:
    """
    Score how much this role would strengthen a path to Anthropic.
    10 = frontier AI lab, 5 = generic company.
    """
    combined = f"{company} {role} {post_text}".lower()
    company_lower = company.lower().strip()

    # Tier 1: Frontier AI labs
    for name in TIER_1_COMPANIES:
        if name in combined:
            return 10

    # Company name contains "AI" — likely an AI company
    is_ai_company = (
        company_lower.endswith(" ai")
        or company_lower.endswith(".ai")
        or " ai " in f" {company_lower} "
        or company_lower.startswith("ai ")
        or re.search(r'\bai\b', company_lower)
    )

    # Tier 2: AI-native core products
    t2_hits = sum(1 for kw in TIER_2_KEYWORDS if kw in combined)
    if t2_hits >= 2:
        return 9
    if t2_hits >= 1 or is_ai_company:
        return 8

    # Tier 3: Developer tools, AI research orgs
    t3_hits = sum(1 for kw in TIER_3_KEYWORDS if kw in combined)
    if t3_hits >= 2:
        return 8
    if t3_hits >= 1:
        return 7

    # Tier 4: Strong tech / B2B
    t4_hits = sum(1 for kw in TIER_4_KEYWORDS if kw in combined)
    if t4_hits >= 2:
        return 7
    if t4_hits >= 1:
        return 6

    return 5  # Generic — still a PM role, just no AI signal


# ══════════════════════════════════════════════════════════════════════════
# EMAIL VALIDATION
# ══════════════════════════════════════════════════════════════════════════

INVALID_EMAIL_PATTERNS = [
    r".*@example\.com$",
    r".*@test\.com$",
    r".*@localhost$",
    r"^noreply@",
    r"^no-reply@",
    r"^donotreply@",
    r"^mailer-daemon@",
    r"^postmaster@",
]


def is_email_valid(email: str) -> tuple[bool, str]:
    if not email or not email.strip():
        return False, "No email provided"
    email = email.strip().lower()
    if not re.match(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$", email):
        return False, f"Malformed: '{email}'"
    for pattern in INVALID_EMAIL_PATTERNS:
        if re.match(pattern, email):
            return False, f"Invalid/noreply: '{email}'"
    return True, "Valid"


# ══════════════════════════════════════════════════════════════════════════
# DEDUP
# ══════════════════════════════════════════════════════════════════════════

def deduplicate_targets(targets: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for t in targets:
        email = t.get("email", "").strip().lower()
        company = t.get("company", "").strip().lower()
        key = email if email else company
        if key and key not in seen:
            seen.add(key)
            unique.append(t)
    return unique


# ══════════════════════════════════════════════════════════════════════════
# MANUAL APPLY REPOSITORY
# ══════════════════════════════════════════════════════════════════════════

def load_manual_apply() -> list[dict]:
    if os.path.exists(MANUAL_APPLY_PATH):
        with open(MANUAL_APPLY_PATH) as f:
            return json.load(f)
    return []


def save_manual_apply(targets: list[dict]):
    """Append to manual_apply.json (deduped by company+role)."""
    existing = load_manual_apply()
    existing_keys = {(t.get("company", "").lower(), t.get("role_mentioned", "").lower()) for t in existing}

    new = []
    for t in targets:
        key = (t.get("company", "").lower(), t.get("role_mentioned", "").lower())
        if key not in existing_keys:
            existing_keys.add(key)
            new.append(t)

    if new:
        existing.extend(new)
        os.makedirs(os.path.dirname(MANUAL_APPLY_PATH), exist_ok=True)
        with open(MANUAL_APPLY_PATH, "w") as f:
            json.dump(existing, f, indent=2)
        logger.info(f"Added {len(new)} roles to manual_apply.json (total: {len(existing)})")


# ══════════════════════════════════════════════════════════════════════════
# MASTER FILTER
# ══════════════════════════════════════════════════════════════════════════

def filter_targets(targets: list[dict], min_trajectory_score: int = 0) -> dict:
    """
    Run all guardrails. Returns dict with:
      - qualified:     PM role + valid email → auto-send
      - manual_apply:  PM role but no email / says "apply on website" → save for manual action
      - rejected_role: wrong role → skip
      - rejected_email: bad email format → skip
      - stats: counts
    """
    results = {
        "qualified": [],
        "manual_apply": [],
        "rejected_role": [],
        "rejected_email": [],
        "stats": {},
    }

    targets = deduplicate_targets(targets)

    for t in targets:
        email = t.get("email", "").strip()
        role = t.get("role_mentioned", "")
        company = t.get("company", "")
        post_text = t.get("post_text", "")

        # 1. Role check — is this a PM/GTM role?
        role_ok, role_reason = is_role_qualified(role, post_text)
        if not role_ok:
            t["reject_reason"] = role_reason
            results["rejected_role"].append(t)
            continue

        # 2. Score trajectory relevance
        t["trajectory_score"] = score_anthropic_trajectory(company, role, post_text)

        # 3. Check if it's a "manual apply" situation
        if not email or has_manual_apply_signal(post_text):
            t["manual_reason"] = "No email" if not email else "Post says apply on website/DM"
            results["manual_apply"].append(t)
            continue

        # 4. Email validation
        email_ok, email_reason = is_email_valid(email)
        if not email_ok:
            t["reject_reason"] = email_reason
            results["rejected_email"].append(t)
            continue

        # 5. Trajectory score filter (optional)
        if t["trajectory_score"] < min_trajectory_score:
            t["manual_reason"] = f"Trajectory score {t['trajectory_score']} < {min_trajectory_score}"
            results["manual_apply"].append(t)
            continue

        results["qualified"].append(t)

    # Sort qualified by trajectory score (best first)
    results["qualified"].sort(key=lambda x: -x.get("trajectory_score", 0))

    results["stats"] = {
        "total_input": len(targets),
        "qualified": len(results["qualified"]),
        "manual_apply": len(results["manual_apply"]),
        "rejected_role": len(results["rejected_role"]),
        "rejected_email": len(results["rejected_email"]),
    }

    # Auto-save manual apply targets
    if results["manual_apply"]:
        save_manual_apply(results["manual_apply"])

    return results


def print_filter_report(results: dict) -> str:
    """Print human-readable filter report."""
    lines = []
    stats = results["stats"]

    lines.append(f"\n{'='*70}")
    lines.append(f"GUARDRAILS FILTER REPORT (Anthropic-trajectory optimized)")
    lines.append(f"{'='*70}")
    lines.append(f"Total scanned:        {stats['total_input']}")
    lines.append(f"Qualified (auto-send): {stats['qualified']}")
    lines.append(f"Manual apply (saved):  {stats['manual_apply']}")
    lines.append(f"Rejected (wrong role): {stats['rejected_role']}")
    lines.append(f"Rejected (bad email):  {stats['rejected_email']}")
    lines.append(f"{'='*70}")

    if results["qualified"]:
        lines.append(f"\n--- QUALIFIED (auto-send) ---")
        for i, t in enumerate(results["qualified"], 1):
            lines.append(
                f"  [{i:2d}] {t.get('company',''):25s} | "
                f"{t.get('role_mentioned',''):40s} | "
                f"AI-trajectory: {t.get('trajectory_score', '?')}/10 | "
                f"{t.get('email','')}"
            )

    if results["manual_apply"]:
        lines.append(f"\n--- MANUAL APPLY (saved to manual_apply.json) ---")
        for t in results["manual_apply"]:
            reason = t.get("manual_reason", "")
            lines.append(
                f"  [M] {t.get('company',''):25s} | "
                f"{t.get('role_mentioned',''):40s} | "
                f"AI-trajectory: {t.get('trajectory_score', '?')}/10 | "
                f"{reason}"
            )

    if results["rejected_role"][:10]:  # Show first 10
        lines.append(f"\n--- REJECTED (wrong role, showing first 10 of {len(results['rejected_role'])}) ---")
        for t in results["rejected_role"][:10]:
            lines.append(
                f"  [X] {t.get('company',''):25s} | "
                f"{t.get('role_mentioned',''):40s} | "
                f"{t.get('reject_reason','')}"
            )

    report = "\n".join(lines)
    print(report)
    return report
