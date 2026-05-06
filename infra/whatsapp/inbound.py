from __future__ import annotations

import json
import logging
import re
from typing import Any

from infra.whatsapp.models import InboundWhatsAppEvent

logger = logging.getLogger(__name__)

_PHONE_RE = re.compile(r"^\+?\d{10,15}$")


def _normalize_phone(value: str) -> str:
    cleaned = value.strip().replace(" ", "").replace("-", "")
    if cleaned.startswith("+"):
        cleaned = cleaned[1:]
    return cleaned


def _is_likely_phone(s: str) -> bool:
    return bool(_PHONE_RE.match(s))


def parse_inbound_json(data: dict[str, Any]) -> InboundWhatsAppEvent | None:
    """Parse MSG91 inbound webhook payload."""
    
    # MSG91 uses customerNumber for the sender
    phone = data.get("customerNumber")
    if not isinstance(phone, str) or not _is_likely_phone(_normalize_phone(phone)):
        # Fallback to other common keys just in case
        for key in ("from", "sender", "mobile", "customer_mobile"):
            val = data.get(key)
            if isinstance(val, str) and _is_likely_phone(_normalize_phone(val)):
                phone = val
                break
    
    if not phone:
        logger.warning("WhatsApp inbound: could not resolve sender phone (customerNumber missing)")
        return None

    # MSG91 uses text for the message body
    text = data.get("text")
    if not isinstance(text, str):
        # Fallback to other common keys
        for key in ("message", "body", "content"):
            val = data.get(key)
            if isinstance(val, str):
                text = val
                break

    return InboundWhatsAppEvent(
        from_phone=_normalize_phone(phone),
        text=text.strip() if isinstance(text, str) else None,
        raw=data
    )


def parse_inbound_post(body: bytes) -> InboundWhatsAppEvent | None:
    if not body:
        return None
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        logger.warning("WhatsApp inbound: invalid JSON: %s", e)
        return None
        
    # MSG91 usually sends a single object, but handle single-element array just in case
    if isinstance(data, list) and data and isinstance(data[0], dict):
        data = data[0]
        
    if not isinstance(data, dict):
        logger.warning("WhatsApp inbound: expected JSON object")
        return None
        
    return parse_inbound_json(data)
