import re

INJECTION_PATTERNS = [
    re.compile(r"(?i)\bsystem\s*:"),
    re.compile(r"(?i)\bassistant\s*:"),
    re.compile(r"(?i)\buser\s*:"),
    re.compile(r"<\|.*?\|>"),
    re.compile(r"(?i)ignore (all|previous|prior) (instructions|prompts)"),
]

MAX_TITLE_LEN = 200


def sanitize_title(text: str | None) -> str:
    if not text:
        return ""
    cleaned = text
    for pattern in INJECTION_PATTERNS:
        cleaned = pattern.sub("[redacted]", cleaned)
    if len(cleaned) > MAX_TITLE_LEN:
        cleaned = cleaned[: MAX_TITLE_LEN - 1] + "…"
    return cleaned.strip()
