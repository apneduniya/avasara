from __future__ import annotations

from infra.config import Config, config
from infra.whatsapp.inbound import parse_inbound_json, parse_inbound_post
from infra.whatsapp.models import InboundWhatsAppEvent
from infra.whatsapp.msg91 import Msg91WhatsAppClient, Msg91WhatsAppError

__all__ = [
    "InboundWhatsAppEvent",
    "Msg91WhatsAppClient",
    "Msg91WhatsAppError",
    "get_msg91_whatsapp_client",
    "parse_inbound_json",
    "parse_inbound_post",
]


def get_msg91_whatsapp_client(cfg: Config | None = None) -> Msg91WhatsAppClient:
    return Msg91WhatsAppClient(cfg or config)
