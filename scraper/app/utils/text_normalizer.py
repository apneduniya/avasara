import codecs
import html
import re

from app.utils.html_sanitizer import HTMLSanitizerAdvanced


def _decode_escaped_unicode(value: str) -> str:
    """Decode escaped unicode when payload still contains literal \\uXXXX sequences."""
    if "\\u" not in value:
        return value

    try:
        decoded = codecs.decode(value, "unicode_escape")
        return decoded if isinstance(decoded, str) else value
    except Exception:
        return value


def normalize_description_text(value: str) -> str:
    """
    Normalize noisy HTML/escaped text payloads into cleaner markdown-like plain text.

    Steps:
    1. Decode escaped unicode if present (e.g. \\u003C)
    2. Decode HTML entities
    3. Sanitize HTML while preserving useful structure and links
    4. Collapse excess whitespace/newlines
    """
    if not value or not value.strip():
        return ""

    text = _decode_escaped_unicode(value)
    text = html.unescape(text)
    text = HTMLSanitizerAdvanced().sanitize_with_structure(text)

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)

    return text.strip()
