#!/usr/bin/env python3
"""
Exhaustive HN Who is Hiring scraper for India/Dubai emails.
Fetches ALL comments from 2023-2026 threads and extracts India/Dubai related contacts.
"""

import json
import re
import time
import urllib.request
import urllib.error
from html import unescape
from typing import Optional

# All 2023-2026 thread IDs
THREAD_IDS = [
    ("47601859", "April 2026"),
    ("47219668", "March 2026"),
    ("46857488", "February 2026"),
    ("46466074", "January 2026"),
    ("46108941", "December 2025"),
    ("45800465", "November 2025"),
    ("45438503", "October 2025"),
    ("45093192", "September 2025"),
    ("44757794", "August 2025"),
    ("44434576", "July 2025"),
    ("44159528", "June 2025"),
    ("43858554", "May 2025"),
    ("43547611", "April 2025"),
    ("43243024", "March 2025"),
    ("42919502", "February 2025"),
    ("42575537", "January 2025"),
    ("42297424", "December 2024"),
    ("42017580", "November 2024"),
    ("41709301", "October 2024"),
    ("41425910", "September 2024"),
    ("41129813", "August 2024"),
    ("40846428", "July 2024"),
    ("40563283", "June 2024"),
    ("40224213", "May 2024"),
    ("39894820", "April 2024"),
    ("39562986", "March 2024"),
    ("39217310", "February 2024"),
    ("38842977", "January 2024"),
    ("38490811", "December 2023"),
    ("38099086", "November 2023"),
    ("37739028", "October 2023"),
    ("37351667", "September 2023"),
    ("36956867", "August 2023"),
    ("36573871", "July 2023"),
    ("36152014", "June 2023"),
    ("35773707", "May 2023"),
    ("35424807", "April 2023"),
    ("34983767", "March 2023"),
    ("34612353", "February 2023"),
    ("34219335", "January 2023"),
]

# India city keywords (very comprehensive)
INDIA_CITIES = [
    "bangalore", "bengaluru", "bengalore", "blr",
    "mumbai", "bombay",
    "delhi", "new delhi", "ncr", "noida", "gurgaon", "gurugram", "faridabad",
    "hyderabad", "hyd", "cyberabad",
    "chennai", "madras",
    "pune", "poona",
    "kolkata", "calcutta",
    "ahmedabad", "amdavad",
    "jaipur", "pink city",
    "kochi", "cochin",
    "thiruvananthapuram", "trivandrum",
    "coimbatore", "kovai",
    "indore",
    "chandigarh",
    "lucknow",
    "nagpur",
    "visakhapatnam", "vizag",
    "bhubaneswar",
    "goa",
    "mangalore", "mangaluru",
    "surat",
    "vadodara", "baroda",
    "patna",
    "bhopal",
    "agra",
    "nashik",
    "jabalpur",
    "raipur",
    "mysore", "mysuru",
]

# India/Dubai country keywords
INDIA_KEYWORDS = [
    "india", "indian", "bharat",
    "india-based", "india based",
    "pan-india", "pan india",
]

DUBAI_KEYWORDS = [
    "dubai", "uae", "abu dhabi", "abu-dhabi",
    "sharjah", "ajman", "fujairah", "ras al khaimah",
    "mena", "middle east", "gcc",
    "emirati",
]

# Indian company names (very comprehensive)
INDIAN_COMPANIES = [
    "razorpay", "cred", "groww", "zerodha", "flipkart", "swiggy", "zomato",
    "meesho", "phonepe", "paytm", "freshworks", "zoho", "postman",
    "browserstack", "hasura", "chargebee", "darwinbox", "leena ai",
    "uniphore", "yellow.ai", "observe.ai", "fractal", "haptik",
    "byju", "byjus", "vedantu", "unacademy", "classplus",
    "nykaa", "mamaearth", "boat audio", "lenskart", "urban company",
    "cars24", "oyo", "ola", "rapido", "dunzo", "blinkit", "bigbasket",
    "policybazaar", "acko", "digit insurance", "razorpay",
    "slice", "freo", "uni cards", "jupiter",
    "spinny", "droom", "cardekho",
    "shiprocket", "delhivery", "ecom express",
    "tata digital", "reliance jio", "airtel", "juspay",
    "clevertap", "moengage", "webengage", "netcore",
    "leadsquared", "kapture crm", "eka software",
    "ola cabs", "rapido", "yulu",
    "open financial", "fi money", "niyo", "epifi",
    "setu", "decentro", "m2p fintech",
    "mindtree", "mphasis", "hexaware", "coforge",
    "persistent systems", "mastech", "sonata software",
    "infoedge", "naukri", "99acres", "jeevansathi",
    "justdial", "indiamart", "tradeindia",
    "sharechat", "josh", "koo", "moj",
    "glance", "dailyhunt", "inshorts",
    "vedic meet", "jio meet",
    "smallcase", "kuvera", "scripbox",
    "kredx", "indifi", "lendingkart", "capital float",
    "innovaccer", "portea", "practo", "1mg",
    "doceree", "healthians", "thyrocare",
    "rural handmade", "kraftly",
    "zetwerk", "infra.market", "moglix",
    "rivigo", "blackbuck", "nimbbl",
    "agnikul", "skyroot", "pixxel",
    "niramai", "sigtuple", "tricog",
    "plivo", "kaleyra", "gupshup",
    "signzy", "digio", "veri5digital",
    "finarkein", "saafe", "signzy",
    "testsigma", "qmetry", "browserstack",
    "helpshift", "freshdesk", "kayako",
    "darwinbox", "greythr", "sumhr",
    "capillary", "vinculum", "unicommerce",
    "between", "superops", "infraon",
    "kissflow", "leena.ai", "keka",
    "healthifyme", "cure.fit", "fitternity",
    "spinach", "plum", "onsurity",
    "bombay shaving", "man matters",
    "pepper content", "vokal", "kutumb",
    "mindhouse", "wakefit", "sleepy owl",
    "beardo", "wow skin", "mcaffeine",
    "the moms co", "mamaearth",
    "mfine", "good health company",
    "eka.care", "doceree", "clinikk",
    "tata 1mg", "apollo 247",
    "pharmeasy", "netmeds",
    "snapdeal", "shopclues",
    "craftsvilla", "jaypore",
    "hopscotch", "firstcry",
    "housejoy", "zimmber",
    "quikr", "olx india",
    "elara", "crownit",
    "earlysalary", "cashe", "moneyview",
    "axio", "idfc first",
    "clix capital", "iifl",
]

# Indian TLDs
INDIAN_TLDS = [r"\.in\b", r"\.co\.in\b"]

# Email patterns
EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE
)

# Obfuscated email patterns
OBFUSCATED_PATTERNS = [
    # "name [at] company [dot] com"
    re.compile(
        r"([a-zA-Z0-9._%+\-]+)\s*[\[\(]?\s*(?:at|@)\s*[\]\)]?\s*([a-zA-Z0-9.\-]+)\s*[\[\(]?\s*(?:dot|\.)\s*[\]\)]?\s*([a-zA-Z]{2,})",
        re.IGNORECASE
    ),
    # "name AT company DOT com"
    re.compile(
        r"([a-zA-Z0-9._%+\-]+)\s+AT\s+([a-zA-Z0-9.\-]+)\s+DOT\s+([a-zA-Z]{2,})",
        re.IGNORECASE
    ),
]


def fetch_url(url: str, retries: int = 3) -> Optional[dict]:
    """Fetch JSON from URL with retries."""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, json.JSONDecodeError, Exception) as e:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
            else:
                print(f"    [ERROR] Failed to fetch {url}: {e}")
                return None


def extract_emails_from_text(text: str) -> list:
    """Extract both standard and obfuscated emails from text."""
    emails = []

    # Standard emails
    for match in EMAIL_REGEX.finditer(text):
        email = match.group(0).lower()
        # Filter out common false positives
        if not any(skip in email for skip in [
            "example.com", "test.com", "foo.com", "bar.com",
            "yourcompany.com", "company.com", "email.com",
            "domain.com", "placeholder.com",
        ]):
            emails.append(email)

    # Obfuscated emails
    for pattern in OBFUSCATED_PATTERNS:
        for match in pattern.finditer(text):
            try:
                local = match.group(1).strip()
                domain = match.group(2).strip()
                tld = match.group(3).strip()
                email = f"{local}@{domain}.{tld}".lower()
                if len(local) >= 2 and len(domain) >= 2:
                    emails.append(email)
            except (IndexError, AttributeError):
                pass

    return list(set(emails))


def is_india_or_dubai(text: str) -> tuple:
    """Check if text is India or Dubai related. Returns (is_match, region)."""
    text_lower = text.lower()

    # Check Indian cities
    for city in INDIA_CITIES:
        if city in text_lower:
            return True, "india"

    # Check India keywords
    for kw in INDIA_KEYWORDS:
        if kw in text_lower:
            return True, "india"

    # Check Indian companies
    for company in INDIAN_COMPANIES:
        if company.lower() in text_lower:
            return True, "india"

    # Check Indian TLDs in emails
    for tld_pattern in INDIAN_TLDS:
        if re.search(tld_pattern, text, re.IGNORECASE):
            return True, "india"

    # Check Dubai/UAE
    for kw in DUBAI_KEYWORDS:
        if kw in text_lower:
            return True, "dubai"

    return False, None


def get_trajectory_score(text: str, company_name: str) -> int:
    """Score AI trajectory 5-10."""
    text_lower = (text + " " + company_name).lower()

    # Score 10: Frontier AI labs
    frontier = ["openai", "anthropic", "deepmind", "google ai", "meta ai", "mistral"]
    for f in frontier:
        if f in text_lower:
            return 10

    # Score 9: AI-native (has AI in name, LLM/agent/model focus)
    ai_native = [
        "llm", "large language model", "generative ai", "gen ai", "genai",
        "gpt", "claude", "gemini", "llama", "ai agent", "agentic",
        " ai ", " ml ", "machine learning", "deep learning",
        "neural network", "transformer", "foundation model",
        "vector", "embedding", "rag ", "retrieval augmented",
    ]
    if any(kw in text_lower for kw in ai_native):
        # Check if company name includes AI
        if " ai" in company_name.lower() or "ai " in company_name.lower():
            return 9
        return 8

    # Score 8: AI-adjacent, strong tech
    ai_adjacent = [
        "artificial intelligence", "computer vision", "nlp", "natural language",
        "predictive", "recommendation", "personalization", "automation",
        "platform", "api", "developer tool", "devtool", "infrastructure",
        "cloud", "data platform", "analytics platform",
        "observe.ai", "uniphore", "yellow.ai", "haptik", "fractal",
    ]
    if any(kw in text_lower for kw in ai_adjacent):
        return 8

    # Score 7: B2B SaaS, dev tools
    b2b_saas = [
        "saas", "b2b", "enterprise software", "crm", "erp", "hrtech",
        "fintech", "insurtech", "edtech", "healthtech", "legaltech",
        "product management", "product analytics", "growth",
        "freshworks", "zoho", "chargebee", "clevertap", "moengage",
        "leadsquared", "kapture", "kissflow",
    ]
    if any(kw in text_lower for kw in b2b_saas):
        return 7

    # Score 6: Other tech
    tech_general = [
        "software", "technology", "tech", "startup", "venture",
        "mobile app", "web app", "ecommerce", "marketplace",
        "logistics", "supply chain", "payments", "neobank",
    ]
    if any(kw in text_lower for kw in tech_general):
        return 6

    return 5


def extract_company_name(text: str) -> str:
    """Extract company name from first line(s) of HN comment."""
    # HN comments typically start with "Company | Location | Role | ..."
    lines = text.strip().split("\n")
    first_line = lines[0].strip() if lines else text[:100]

    # Split by common delimiters
    parts = re.split(r"\s*[\|/\\–—]\s*", first_line)
    if parts:
        company = parts[0].strip()
        # Clean up HTML entities
        company = unescape(company)
        # Limit length
        if len(company) > 80:
            company = company[:80]
        return company
    return first_line[:80]


def extract_person_name(text: str) -> str:
    """Try to extract person name from email/contact mention."""
    # Look for "I'm [Name]", "My name is [Name]", "[Name] here"
    patterns = [
        re.compile(r"(?:i'm|i am|my name is|hi,?\s+i'm)\s+([A-Z][a-z]+ [A-Z][a-z]+)", re.IGNORECASE),
        re.compile(r"([A-Z][a-z]+ [A-Z][a-z]+)\s+here\b", re.IGNORECASE),
        re.compile(r"(?:reach|contact|email)\s+(?:me\s+at\s+)?([A-Z][a-z]+)", re.IGNORECASE),
        re.compile(r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?),\s+(?:PM|Product|Founder|CEO|CTO|Head)", re.MULTILINE),
    ]
    for p in patterns:
        m = p.search(text)
        if m:
            return m.group(1).strip()
    return ""


def extract_role(text: str) -> str:
    """Extract job role from comment."""
    role_patterns = [
        re.compile(r"(?:hiring|looking for|seeking|position[s]?(?:\s+for)?|role[s]?(?:\s+for)?)[:\s]+([^|\n.]{5,60})", re.IGNORECASE),
        re.compile(r"((?:senior|lead|staff|principal|associate|head of|director of|VP of)?\s*(?:product manager|PM|GTM|product marketing|growth|chief product)[^|\n.]{0,40})", re.IGNORECASE),
        re.compile(r"(?:product manager|PM|GTM|product marketing|growth manager)[^|\n.]{0,40}", re.IGNORECASE),
    ]
    for p in role_patterns:
        m = p.search(text)
        if m:
            role = m.group(0).strip() if "group(1)" not in str(p.pattern) else m.group(1).strip()
            role = unescape(role)
            return role[:100]
    return "Product Manager"


def extract_location(text: str) -> str:
    """Extract location from comment."""
    text_lower = text.lower()

    # Check specific cities first
    all_location_kw = (
        [(c, "India") for c in INDIA_CITIES] +
        [("india", "India"), ("bengaluru", "Bengaluru, India"), ("bangalore", "Bengaluru, India"),
         ("mumbai", "Mumbai, India"), ("delhi", "Delhi, India"), ("hyderabad", "Hyderabad, India"),
         ("pune", "Pune, India"), ("chennai", "Chennai, India"), ("noida", "Noida, India"),
         ("gurgaon", "Gurgaon, India"), ("gurugram", "Gurugram, India")] +
        [(c, "Dubai, UAE") for c in DUBAI_KEYWORDS[:5]]
    )

    for kw, loc in all_location_kw:
        if kw in text_lower:
            return loc

    return "India/UAE"


def flatten_comments(item: dict, depth: int = 0) -> list:
    """Recursively flatten all comments from an HN item tree."""
    comments = []
    if item is None:
        return comments

    # This item itself is a comment
    if item.get("type") == "comment" and item.get("text"):
        comments.append(item)

    # Process children
    children = item.get("children", [])
    if children:
        for child in children:
            if child:
                comments.extend(flatten_comments(child, depth + 1))

    return comments


def process_thread(thread_id: str, thread_name: str) -> list:
    """Fetch and process a single HN thread."""
    url = f"https://hn.algolia.com/api/v1/items/{thread_id}"
    print(f"  Fetching {thread_name} (ID: {thread_id})...")

    data = fetch_url(url)
    if not data:
        return []

    # Flatten all comments
    comments = flatten_comments(data)
    print(f"    Got {len(comments)} comments")

    results = []
    seen_emails = set()

    for comment in comments:
        text_html = comment.get("text", "") or ""
        # Clean HTML tags
        text_clean = re.sub(r"<[^>]+>", " ", text_html)
        text_clean = unescape(text_clean)
        text_clean = re.sub(r"\s+", " ", text_clean).strip()

        if not text_clean:
            continue

        # Check if India/Dubai related
        is_match, region = is_india_or_dubai(text_clean)
        if not is_match:
            continue

        # Extract emails
        emails = extract_emails_from_text(text_clean)

        # Also check raw HTML for emails (sometimes in href)
        emails_html = extract_emails_from_text(text_html)
        emails = list(set(emails + emails_html))

        if not emails:
            # Still record the comment for manual review if interesting
            # But skip for now — we want email contacts
            continue

        company = extract_company_name(text_clean)
        person = extract_person_name(text_clean)
        role = extract_role(text_clean)
        location = extract_location(text_clean)
        score = get_trajectory_score(text_clean, company)

        for email in emails:
            if email in seen_emails:
                continue

            # Skip clearly invalid or system emails
            if any(skip in email for skip in [
                "noreply", "no-reply", "do-not-reply", "donotreply",
                "support@", "admin@", "info@example", "test@test",
                "user@", "someone@", "person@", "you@", "me@",
                "yourname@", "name@", "email@", "contact@example",
                "hello@example", "hi@example",
            ]):
                continue

            seen_emails.add(email)

            results.append({
                "email": email,
                "company": company,
                "person": person,
                "role": role,
                "location": location,
                "region": region,
                "trajectory_score": score,
                "thread": thread_name,
                "comment_id": comment.get("id", ""),
                "full_text": text_clean[:2000],  # Preserve full comment
                "author": comment.get("author", ""),
            })

    print(f"    Found {len(results)} India/Dubai emails in {thread_name}")
    return results


def main():
    all_results = []
    seen_global_emails = set()

    print(f"Processing {len(THREAD_IDS)} threads from 2023-2026...\n")

    for thread_id, thread_name in THREAD_IDS:
        try:
            results = process_thread(thread_id, thread_name)

            # Global dedup
            for r in results:
                if r["email"] not in seen_global_emails:
                    seen_global_emails.add(r["email"])
                    all_results.append(r)

            time.sleep(0.5)  # Rate limit
        except Exception as e:
            print(f"    [ERROR] Failed {thread_name}: {e}")
            continue

    print(f"\n{'='*60}")
    print(f"TOTAL UNIQUE EMAILS FOUND: {len(all_results)}")
    print(f"{'='*60}")

    # Sort by trajectory score descending
    all_results.sort(key=lambda x: x["trajectory_score"], reverse=True)

    # Save to JSON
    output_path = "/Users/bholabhaloo/Documents/Automation Job/data/hn_india_dubai_emails.json"
    with open(output_path, "w") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\nSaved to: {output_path}")

    # Print summary by region and score
    india = [r for r in all_results if r["region"] == "india"]
    dubai = [r for r in all_results if r["region"] == "dubai"]

    print(f"\nIndia: {len(india)} emails")
    print(f"Dubai/UAE: {len(dubai)} emails")

    print("\nTop 20 by trajectory score:")
    for r in all_results[:20]:
        print(f"  [{r['trajectory_score']}] {r['email']} | {r['company'][:40]} | {r['location']}")

    # Print all for inspection
    print(f"\n{'='*60}")
    print("FULL LIST:")
    print("all_results =", json.dumps(all_results, indent=2, ensure_ascii=False))

    return all_results


if __name__ == "__main__":
    main()
