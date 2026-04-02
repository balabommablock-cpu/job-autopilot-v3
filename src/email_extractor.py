import re

EMAIL_PATTERN = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"

SKIP_PREFIXES = ["noreply@", "no-reply@", "donotreply@", "mailer-daemon@", "postmaster@"]


def extract_email(text: str):  # -> Optional[str]
    cleaned = text.lower()
    cleaned = re.sub(r"\s*\[at\]\s*", "@", cleaned)
    cleaned = re.sub(r"\s*\(at\)\s*", "@", cleaned)
    cleaned = re.sub(r"\s*\[dot\]\s*", ".", cleaned)
    cleaned = re.sub(r"\s*\(dot\)\s*", ".", cleaned)
    cleaned = re.sub(r"\s+@\s+", "@", cleaned)

    emails = re.findall(EMAIL_PATTERN, cleaned)
    return next((e for e in emails if not any(s in e for s in SKIP_PREFIXES)), None)
