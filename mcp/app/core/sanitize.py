import re

INJECTION_PATTERNS = [
    re.compile(r"(?i)\bsystem\s*:"),
    re.compile(r"(?i)\bassistant\s*:"),
    re.compile(r"(?i)\buser\s*:"),
    re.compile(r"<\|.*?\|>"),
    re.compile(r"(?i)ignore (all|previous|prior) (instructions|prompts)"),
]

MAX_TITLE_LEN = 200
MAX_TEXT_LEN = 4000


def sanitize_title(text: str | None) -> str:
    if not text:
        return ""
    cleaned = text
    for pattern in INJECTION_PATTERNS:
        cleaned = pattern.sub("[redacted]", cleaned)
    if len(cleaned) > MAX_TITLE_LEN:
        cleaned = cleaned[: MAX_TITLE_LEN - 1] + "…"
    return cleaned.strip()


def sanitize_text(text: str | None, *, max_len: int = MAX_TEXT_LEN) -> str | None:
    if text is None:
        return None
    cleaned = str(text)
    for pattern in INJECTION_PATTERNS:
        cleaned = pattern.sub("[redacted]", cleaned)
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 1] + "…"
    return cleaned.strip()
