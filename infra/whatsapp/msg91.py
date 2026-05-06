from __future__ import annotations

import logging
from typing import Any

import httpx

from infra.config import Config, config

logger = logging.getLogger(__name__)


class Msg91WhatsAppError(Exception):
    """MSG91 WhatsApp API returned an error response."""

    def __init__(self, message: str, *, status_code: int | None = None, body: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


def _normalize_recipient(to_e164: str) -> str:
    s = to_e164.strip().replace(" ", "").replace("-", "")
    if s.startswith("+"):
        s = s[1:]
    return s


def _parse_msg91_response(resp: httpx.Response) -> dict[str, Any] | None:
    try:
        data = resp.json()
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _response_indicates_failure(data: dict[str, Any]) -> str | None:
    """Return error message if MSG91 JSON says failure, else None."""
    if data.get("hasError") is True or (data.get("status") or "").lower() == "fail":
        err = data.get("errors")
        if err is None:
            return "MSG91 reported failure with no error message"
        if isinstance(err, str):
            return err
        return str(err)
    return None


class Msg91WhatsAppClient:
    """Send WhatsApp session text via MSG91 HTTP API (control.msg91.com query-param style)."""

    def __init__(self, cfg: Config | None = None):
        self._cfg = cfg or config

    async def send_session_text(self, to_e164: str, text: str) -> None:
        auth = (self._cfg.MSG91_AUTHKEY or "").strip()
        if not auth:
            raise Msg91WhatsAppError("MSG91_AUTHKEY is not configured")

        integrated = (self._cfg.MSG91_WHATSAPP_INTEGRATED_NUMBER or "").strip()
        if not integrated:
            raise Msg91WhatsAppError("MSG91_WHATSAPP_INTEGRATED_NUMBER is not configured")

        recipient = _normalize_recipient(to_e164)
        if not recipient:
            raise Msg91WhatsAppError("recipient phone is empty")

        base = self._cfg.MSG91_WHATSAPP_BASE_URL.rstrip("/")
        path = self._cfg.MSG91_WHATSAPP_SEND_PATH
        if not path.startswith("/"):
            path = "/" + path
        url = f"{base}{path}"

        params = {
            "text": text,
            "content_type": "text",
            "recipient_number": recipient,
            "integrated_number": integrated,
        }
        headers = {
            "authkey": auth,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        timeout = httpx.Timeout(self._cfg.MSG91_WHATSAPP_REQUEST_TIMEOUT_S)

        async with httpx.AsyncClient(timeout=timeout) as client:
            # We use content=b"" instead of json={} to match your working curl precisely (0-byte body)
            resp = await client.post(url, params=params, content=b"", headers=headers)

        parsed = _parse_msg91_response(resp)
        api_err = parsed and _response_indicates_failure(parsed)

        if resp.status_code >= 400 or api_err:
            detail = api_err or resp.text[:2000]
            logger.error(
                "MSG91 WhatsApp send failed http=%s api_err=%s body=%s",
                resp.status_code,
                api_err,
                resp.text[:2000],
            )
            raise Msg91WhatsAppError(
                f"MSG91 WhatsApp API error: {detail}",
                status_code=resp.status_code,
                body=resp.text,
            )

        logger.info("MSG91 WhatsApp send ok recipient=%s", recipient)
