import hmac

from fastapi import APIRouter, HTTPException, Query, Request

from app.core.logging import logger
from app.core.rate_limit import limiter
from infra.config import config
from infra.whatsapp import Msg91WhatsAppError, get_msg91_whatsapp_client, parse_inbound_post

whatsapp_webhook_router = APIRouter()

DUMMY_REPLY_TEXT = "Avasara dev: received your message."


def _webhook_secret_ok(header_val: str, query_val: str, expected: str) -> bool:
    for candidate in (header_val, query_val):
        c = candidate.strip()
        if not c:
            continue
        if len(c) != len(expected):
            continue
        if hmac.compare_digest(c.encode("utf-8"), expected.encode("utf-8")):
            return True
    return False


def _require_webhook_secret_if_configured(request: Request, webhook_secret: str | None) -> None:
    expected = (config.WHATSAPP_INBOUND_WEBHOOK_SECRET or "").strip()
    if not expected:
        return
    header = request.headers.get("X-Avasara-Webhook-Secret") or ""
    query = (webhook_secret or "").strip()
    if not _webhook_secret_ok(header, query, expected):
        raise HTTPException(status_code=401, detail="Invalid webhook secret")


@whatsapp_webhook_router.get("/inbound")
@limiter.exempt
async def whatsapp_inbound_get() -> dict[str, str]:
    return {"status": "ok"}


@whatsapp_webhook_router.post("/inbound")
@limiter.exempt
async def whatsapp_inbound_post(
    request: Request,
    webhook_secret: str | None = Query(None, description="Optional when WHATSAPP_INBOUND_WEBHOOK_SECRET is set"),
) -> dict[str, object]:
    _require_webhook_secret_if_configured(request, webhook_secret)
    body = await request.body()
    logger.debug("WhatsApp inbound raw_len=%s", len(body))

    event = parse_inbound_post(body)
    if not event:
        logger.info("WhatsApp inbound: unparseable or empty payload")
        return {"ok": True, "handled": False}

    if not (config.MSG91_AUTHKEY or "").strip():
        logger.warning("WhatsApp inbound: MSG91_AUTHKEY not set; skipping outbound reply")
        return {"ok": True, "handled": True, "sent": False, "reason": "no_msg91_authkey"}

    try:
        client = get_msg91_whatsapp_client()
        await client.send_session_text(event.from_phone, DUMMY_REPLY_TEXT)
    except Msg91WhatsAppError as e:
        logger.error("WhatsApp inbound: MSG91 send failed: %s", e)
        return {"ok": True, "handled": True, "sent": False, "error": str(e)}

    return {"ok": True, "handled": True, "sent": True}
