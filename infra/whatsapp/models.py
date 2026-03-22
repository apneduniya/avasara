"""MSG91 WhatsApp webhook models.

Env vars used with this module (also on ``Config`` in ``infra.config``):

- ``MSG91_AUTHKEY`` — required for outbound send via MSG91.
- ``MSG91_WHATSAPP_BASE_URL`` — API host (default ``https://control.msg91.com``).
- ``MSG91_WHATSAPP_SEND_PATH`` — path for session/outbound text send.
- ``MSG91_WHATSAPP_INTEGRATED_NUMBER`` — your integrated WA business number (digits, country code).
- ``MSG91_WHATSAPP_REQUEST_TIMEOUT_S`` — HTTP timeout for MSG91 calls.
- ``WHATSAPP_INBOUND_WEBHOOK_SECRET`` — optional shared secret for POST verification.

If MSG91 sends fields under different keys, extend the extraction logic in
``parse_inbound_json`` (``infra/whatsapp/inbound.py``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class InboundWhatsAppEvent:
    """Normalized inbound message after parsing provider JSON."""

    from_phone: str
    text: str | None
    raw: dict[str, Any] = field(default_factory=dict)
