import hashlib
import logging
import os
from datetime import date, datetime, timezone

import sentry_sdk
from sqlalchemy import text

from infra.config import config
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


def init_sentry() -> None:
    if not getattr(config, "SENTRY_ENABLED", False):
        return
    dsn = getattr(config, "SENTRY_DSN", "") or ""
    if not dsn:
        return
    sentry_sdk.init(
        dsn=dsn,
        environment=getattr(config, "ENVIRONMENT", "production"),
        traces_sample_rate=0.1,
        send_default_pii=False,
    )


def hash_ip(ip: str | None) -> str:
    if not ip:
        return "unknown"
    salt = os.getenv("MCP_IP_HASH_SALT", "")
    daily = date.today().isoformat()
    return hashlib.sha256(f"{salt}|{daily}|{ip}".encode()).hexdigest()[:32]


_INSERT_SQL = text(
    """
    INSERT INTO mcp_query_events (hashed_ip, query, type, location, ts)
    VALUES (:hashed_ip, :query, :type, :location, :ts)
    """
)


async def log_query_event(
    hashed_ip: str,
    query: str | None,
    type_: str | None,
    location: str | None,
) -> None:
    """Append-only row in mcp_query_events. Source of truth for the kill criterion.

    Best-effort: a logging failure must never break the tool call.
    """
    try:
        async with get_db_session() as session:
            await session.execute(
                _INSERT_SQL,
                {
                    "hashed_ip": hashed_ip,
                    "query": (query or "")[:500],
                    "type": type_,
                    "location": (location or "")[:200],
                    "ts": datetime.now(timezone.utc),
                },
            )
            await session.commit()
    except Exception as e:
        logger.warning("failed to write mcp_query_event: %s", e)
        sentry_sdk.add_breadcrumb(category="mcp", level="warning", message=f"event_write_failed: {e}")


def breadcrumb(query: str | None, type_: str | None, location: str | None) -> None:
    sentry_sdk.add_breadcrumb(
        category="mcp.search",
        level="info",
        data={"query": (query or "")[:200], "type": type_, "location": location},
    )
