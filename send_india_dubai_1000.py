"""
Send 1000+ emails to India/Dubai leads.
Two Gmail accounts, 500 each.
Soham-inspired template with per-company context.
Domain-optimized CV per company.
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

from src.cv_generator import generate_resume
from src.designation import get_designation, is_leadership_role
from src.excel_tracker import append_to_applied, get_applied_emails

# ── Two Gmail accounts ─────────────────────────────────────────────────
ACCOUNTS = [
    {
        "email": "rishabh.balabomma@gmail.com",
        "password": "vaqp wiye yzpw flsn",
        "limit": 500,
    },
]

LEADS_PATH = os.path.join("data", "india_dubai_1000_leads.json")


# ── Domain classification ──────────────────────────────────────────────
def classify_domain(company, text):
    t = f"{company} {text}".lower()
    if any(w in t for w in ["ai", "ml", "llm", "model", "gpt", "agent", "neural",
                             "deep learning", "inference", "generative", "computer vision",
                             "nlp", "machine learning", "autonomous"]):
        return "ai"
    if any(w in t for w in ["fintech", "financial", "banking", "payment", "credit",
                             "trading", "invest", "wealth", "lending", "insurance",
                             "neobank", "upi"]):
        return "fintech"
    if any(w in t for w in ["health", "medical", "clinical", "patient", "pharma",
                             "biotech", "drug", "genomic", "telemedicine"]):
        return "health"
    if any(w in t for w in ["data", "database", "analytics", "warehouse", "pipeline",
                             "etl", "observability", "monitoring"]):
        return "data"
    if any(w in t for w in ["security", "cyber", "threat", "fraud", "identity", "auth"]):
        return "security"
    if any(w in t for w in ["developer", "devtool", "sdk", "api platform", "cli",
                             "terminal", "ide", "code editor", "runtime", "deploy",
                             "infrastructure", "cloud", "saas platform"]):
        return "devtools"
    if any(w in t for w in ["robot", "hardware", "sensor", "drone", "iot"]):
        return "robotics"
    if any(w in t for w in ["education", "edtech", "learning", "course", "student",
                             "school", "university", "tutor"]):
        return "edtech"
    if any(w in t for w in ["ecommerce", "e-commerce", "marketplace", "retail",
                             "shopping", "d2c", "brand"]):
        return "ecommerce"
    return "b2b"


# ── Context line extraction ────────────────────────────────────────────
def is_valid_lead(lead):
    """Filter out garbage leads with bad company names or missing data."""
    company = lead.get("company", "")
    email = lead.get("email", "")
    if not email or '@' not in email:
        return False
    # Bad company names: too long, start with sentences, contain "engineer"
    if len(company) > 50:
        return False
    if len(company) < 3:
        return False
    if company.lower().startswith(("hey ", "hi ", "hiring ", "looking ", "[hiring",
                                    "http", "https", "remote ", "eu", "us ")):
        return False
    if company.startswith("[") or company.startswith("("):
        return False
    if "engineer" in company.lower() and "software" in company.lower():
        return False
    return True


def extract_context_line(company, text):
    """Extract a concise ~15-word description of what the company does."""
    if not text:
        return "what you're building"

    text = text.replace('\n', ' ').replace('\r', ' ').strip()

    # Split into sentences
    sentences = re.split(r'(?<=[.!?])\s+', text)

    company_clean = company.lower().split('(')[0].split('|')[0].strip()

    best = None
    best_score = -1

    for sent in sentences:
        lower = sent.lower().strip()
        score = 0
        words = sent.split()
        word_count = len(words)

        if word_count < 4 or word_count > 40:
            continue

        # Skip job-listing noise
        if any(w in lower for w in ['salary', 'compensation', 'equity', 'benefits',
                                     'visa', 'interview', 'resume', 'apply here',
                                     'cover letter', 'years of experience',
                                     'full-time', 'part-time', 'we offer',
                                     'perks', 'vacation', 'stock option',
                                     'ideal candidate', 'looking for', 'role you',
                                     'requirements', 'qualifications', 'nice to have',
                                     'you will', 'you should', 'must have',
                                     'responsibilities']):
            continue

        # Strong: "Company is/builds/creates..."
        if any(p in lower for p in [f'{company_clean} is ', f'{company_clean} builds',
                                     f'{company_clean} creates', f'{company_clean} develops',
                                     f'{company_clean} helps', f'{company_clean} provides',
                                     f'{company_clean} enables', f'{company_clean} makes']):
            score += 10

        # Strong: "We build/create/are building..."
        if any(p in lower for p in ['we build', 'we create', 'we develop', 'we help',
                                     'we provide', 'we enable', 'we make', 'we are building',
                                     "we're building", 'we tackle', 'we solve',
                                     'our platform', 'our product', 'our mission']):
            score += 7

        # Medium: descriptive product words
        if any(w in lower for w in ['platform', 'solution', 'tool', 'product',
                                     'software', 'engine', 'system', 'service',
                                     'infrastructure', 'framework', 'application']):
            score += 3

        if company_clean in lower:
            score += 2

        idx = sentences.index(sent)
        if idx < 3:
            score += 2

        if '?' in sent:
            score -= 5
        if 'http' in lower or 'www.' in lower:
            score -= 2

        if score > best_score:
            best_score = score
            best = sent

    if best and best_score >= 2:
        best = best.strip()

        # Remove pipe-separated headers (HN post format) first
        if '|' in best:
            parts = [p.strip() for p in best.split('|')]
            descriptive = [p for p in parts if len(p.split()) >= 3]
            if descriptive:
                best = max(descriptive, key=len)

        # Remove company name prefix (case-insensitive, handles variants)
        # Try full company name, first word, and common patterns
        name_variants = {company_clean}
        # Also try without common suffixes
        for suffix in [' ai', ' labs', ' money', ' tech', ' io', ' inc', ' hq']:
            if company_clean.endswith(suffix):
                name_variants.add(company_clean[:-len(suffix)].strip())
        # Also try just first word if multi-word
        parts = company_clean.split()
        if len(parts) > 1:
            name_variants.add(parts[0])

        best_lower = best.lower()
        for name in name_variants:
            for verb in ['is ', 'builds ', 'creates ', 'develops ', 'helps ',
                         'provides ', 'enables ', 'makes ', 'offers ', '- ',
                         '— ', 'has ', 'was ']:
                pattern = f'{name} {verb}'
                if best_lower.startswith(pattern):
                    best = best[len(pattern):]
                    break
            # Also strip "(YC ...)" prefix after company name
            yc_pattern = re.match(
                rf'^{re.escape(name)}\s*\(yc\s+\w+\)\s+(is |builds |creates |helps |)',
                best_lower)
            if yc_pattern:
                best = best[yc_pattern.end():]
                break

        # Remove leading "building" to avoid "is building — building..."
        if best.lower().startswith('building '):
            best = best[9:]  # len("building ") = 9

        words = best.split()
        if len(words) > 25:
            best = ' '.join(words[:23])
        best = best.rstrip('.').strip()

        # Lowercase first char for sentence flow
        if best:
            best = best[0].lower() + best[1:] if len(best) > 1 else best.lower()
        return best if best else "what you're building in the space"

    # Fallback: first decent sentence
    for sent in sentences[:5]:
        words = sent.split()
        if 5 <= len(words) <= 25:
            result = sent.strip().rstrip('.')
            if len(result.split()) > 22:
                result = ' '.join(result.split()[:20])
            if result and result[0].isupper():
                result = result[0].lower() + result[1:] if len(result) > 1 else result.lower()
            return result

    return "what you're building in the space"


# ── Email composition ──────────────────────────────────────────────────
def compose_email(lead, sender_email):
    company = lead.get("company", "your company")
    # Clean up messy company names
    company_clean = company.split('|')[0].split('(')[0].strip()
    if len(company_clean) > 35:
        company_clean = company_clean[:35].rsplit(' ', 1)[0]

    person = lead.get("person_name") or lead.get("person", "")
    # Extract first name — validate it's a real name
    first_name = None
    JUNK_NAMES = {"hiring", "team", "the", "our", "your", "or", "and", "we", "in",
                  "apply", "founders", "hr", "hey", "hi", "at", "for", "to", "a"}
    if person and len(person) < 30:
        candidate = person.split()[0]
        if (len(candidate) >= 2 and candidate.lower() not in JUNK_NAMES
                and candidate[0].isupper() and candidate.isalpha()):
            first_name = candidate

    text = lead.get("post_text") or lead.get("full_text", "")
    # Prefer researched context line over extracted
    context_line = lead.get("context_line") or extract_context_line(company, text)
    # Lowercase first char for flow
    if context_line and context_line[0].isupper():
        context_line = context_line[0].lower() + context_line[1:]
    domain = lead.get("researched_domain") or classify_domain(company, text)

    # Designation
    role_text = lead.get("role", "Product Manager")
    if is_leadership_role(role_text):
        designation = "VP of Product"
    else:
        designation = "Senior Product Manager"

    greeting = f"Hi {first_name}," if first_name else f"Hi {company_clean} team,"
    subject = f"quick note \u2014 love what {company_clean} is building"

    body = f"""{greeting}

I've been following what {company_clean} is building \u2014 {context_line}. It's the kind of problem I'd want to wake up and solve every day.

I'm a PM at Motilal Oswal who writes production code on weekends. Built this outreach pipeline with Claude as a side project. I've shipped an AI recommendation engine for 1M+ active users, a CDP across 10M+ users, and a cross-border trading platform from scratch.

Resume attached. Happy to chat if there's a fit.

Rishabh Balabomma
{designation} | Motilal Oswal

LinkedIn: linkedin.com/in/brishabhrao/
Portfolio: boredfolio.com/
GitHub: github.com/balabommablock-cpu/

PS: This email was sent by a Claude pipeline I built. The interest is real, the outreach is just efficient."""

    return {
        "subject": subject,
        "body": body,
        "domain": domain,
        "company_clean": company_clean,
        "designation": designation,
    }


def text_to_html(body):
    html = "<html><body style='font-family: Arial, sans-serif; font-size: 14px; line-height: 1.6; color: #333;'>"
    for para in body.split("\n\n"):
        para = para.strip()
        if para:
            para = para.replace("\n", "<br>")
            # Make URLs clickable
            para = re.sub(r'(https?://\S+)', r'<a href="\1">\1</a>', para)
            # Make bare links clickable
            para = re.sub(
                r'(?<!href=")((?:linkedin\.com|boredfolio\.com|github\.com)/\S+)',
                r'<a href="https://\1">\1</a>',
                para,
            )
            html += f"<p>{para}</p>"
    html += "</body></html>"
    return html


def send_batch(targets, account):
    sender_email = account["email"]
    app_password = account["password"]
    limit = account["limit"]

    print(f"\n{'='*60}")
    print(f"ACCOUNT: {sender_email}")
    print(f"TARGETS: {len(targets)} (limit: {limit})")
    print(f"{'='*60}\n")

    print("Connecting to Gmail SMTP...")
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(sender_email, app_password)
    print("Connected.\n")

    sent = 0
    failed = 0

    for target in targets[:limit]:
        email_addr = target["email"].strip()

        # Per-send dedup check
        current_sent = get_applied_emails()
        if email_addr.lower() in current_sent:
            print(f"  [SKIP] Already sent: {email_addr}")
            continue

        draft = compose_email(target, sender_email)
        company_clean = draft["company_clean"]
        domain = draft["domain"]

        # Generate domain-optimized CV
        try:
            resume_path = generate_resume("Product Manager", company_clean, domain=domain)
        except Exception as e:
            print(f"  Resume gen failed for {company_clean}: {e}")
            resume_path = None

        # Build MIME message
        msg = MIMEMultipart("mixed")
        msg["From"] = f"Rishabh Balabomma <{sender_email}>"
        msg["To"] = email_addr
        msg["Subject"] = draft["subject"]
        msg["List-Unsubscribe"] = f"<mailto:{sender_email}?subject=unsubscribe>"

        message_id = f"<{uuid.uuid4()}@gmail.com>"
        msg["Message-ID"] = message_id

        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(draft["body"], "plain"))
        alt.attach(MIMEText(text_to_html(draft["body"]), "html"))
        msg.attach(alt)

        if resume_path and os.path.exists(resume_path):
            with open(resume_path, "rb") as f:
                pdf = MIMEApplication(f.read(), _subtype="pdf")
            pdf.add_header("Content-Disposition", "attachment",
                          filename=os.path.basename(resume_path))
            msg.attach(pdf)

        try:
            server.sendmail(sender_email, email_addr, msg.as_string())
            sent += 1
            print(f"[{sent:3d}] SENT -> {email_addr:45s} | {company_clean[:25]:25s} | {domain}")

            append_to_applied({
                "company": company_clean,
                "role": "Product Manager",
                "person": target.get("person_name") or target.get("person", ""),
                "email": email_addr,
                "post_url": target.get("source", "India/Dubai Leads"),
                "designation_used": draft["designation"],
                "subject_line": draft["subject"],
                "gmail_thread_id": message_id,
                "resume_path": resume_path or "",
            })

            time.sleep(3)

        except smtplib.SMTPDataError as e:
            if "Daily user sending limit exceeded" in str(e):
                print(f"\n*** DAILY LIMIT HIT at {sent} emails ***")
                failed += 1
                break
            failed += 1
            print(f"[X]  FAIL -> {email_addr}: {e}")
            time.sleep(3)

        except Exception as e:
            failed += 1
            print(f"[X]  FAIL -> {email_addr}: {e}")
            # Check connection is alive
            try:
                server.noop()
            except Exception:
                print("  Reconnecting...")
                try:
                    server = smtplib.SMTP("smtp.gmail.com", 587)
                    server.starttls()
                    server.login(sender_email, app_password)
                except Exception as re_e:
                    print(f"  Reconnect failed: {re_e}")
                    break
            time.sleep(3)

    try:
        server.quit()
    except Exception:
        pass

    print(f"\nAccount {sender_email}: {sent} sent, {failed} failed")
    return sent, failed


def main():
    # Load leads
    with open(LEADS_PATH) as f:
        all_leads = json.load(f)

    print(f"Total leads in repository: {len(all_leads)}")

    # Dedup against already sent
    already_sent = get_applied_emails()
    print(f"Already sent (all time): {len(already_sent)}")

    seen = set()
    targets = []
    skipped_bad = 0
    for lead in all_leads:
        email = lead.get("email", "").strip().lower()
        if not email or '@' not in email:
            continue
        if email in already_sent:
            continue
        if email in seen:
            continue
        if not is_valid_lead(lead):
            skipped_bad += 1
            continue
        seen.add(email)
        targets.append(lead)

    print(f"Skipped bad leads: {skipped_bad}")

    print(f"Targets after dedup: {len(targets)}")

    # Sort by score (highest first)
    targets.sort(key=lambda t: t.get("trajectory_score", 5), reverse=True)

    if not targets:
        print("No targets to send!")
        return

    # Split across accounts
    total_sent = 0
    total_failed = 0

    for account in ACCOUNTS:
        if not targets:
            break

        batch_size = min(account["limit"], len(targets))
        batch = targets[:batch_size]
        targets = targets[batch_size:]

        sent, failed = send_batch(batch, account)
        total_sent += sent
        total_failed += failed

        # If we have more targets and another account, refresh dedup
        if targets:
            print(f"\nSwitching accounts... {len(targets)} targets remaining")
            time.sleep(5)

    final_total = len(already_sent) + total_sent
    print(f"\n{'='*60}")
    print(f"FINAL: {total_sent} sent, {total_failed} failed")
    print(f"ALL-TIME TOTAL: {final_total}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
