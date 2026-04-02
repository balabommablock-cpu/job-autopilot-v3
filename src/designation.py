LEADERSHIP_KEYWORDS = [
    "head", "director", "vp", "vice president", "lead", "chief",
    "principal", "group pm", "staff",
]


def is_leadership_role(role_title: str) -> bool:
    lower = role_title.lower()
    return any(kw in lower for kw in LEADERSHIP_KEYWORDS)


def get_designation(role_title: str) -> str:
    if is_leadership_role(role_title):
        return "VP of Product"
    return "Senior Product Manager"


def get_current_title(role_title: str) -> str:
    if is_leadership_role(role_title):
        return "VP of Product at Motilal Oswal Financial Services"
    return "Senior Product Manager at Motilal Oswal Financial Services"
