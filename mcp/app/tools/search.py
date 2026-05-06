import asyncio
import logging
from typing import Literal

from mcp.server.fastmcp import Context, FastMCP

from app.clients.avasara_api import get_client
from app.core.cache import search_cache
from app.core.observability import breadcrumb, hash_ip, log_query_event
from app.core.rate_limit import RateLimited, bucket
from app.core.sanitize import sanitize_title

logger = logging.getLogger(__name__)

OpportunityType = Literal["job", "grant", "bounty", "internship", "event", "hackathon"]
SortBy = Literal["relevance", "trending", "newest", "deadline"]


def _normalize(opp: dict) -> dict:
    return {
        "title": sanitize_title(opp.get("title")),
        "type": opp.get("type"),
        "source": opp.get("source") or opp.get("platform"),
        "location": opp.get("location"),
        "remote": bool(opp.get("remote", False)),
        "reward": opp.get("reward_display") or opp.get("reward"),
        "deadline": opp.get("deadline"),
        "view_link": opp.get("view_link") or opp.get("url"),
    }


def _client_ip(ctx: Context | None) -> str | None:
    if ctx is None:
        return None
    request = getattr(ctx, "request", None)
    if request is None:
        return None
    client = getattr(request, "client", None)
    return getattr(client, "host", None) if client else None


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def search_opportunities(
        ctx: Context,
        query: str | None = None,
        type: OpportunityType | None = None,
        location: str | None = None,
        remote: bool = False,
        sort_by: SortBy = "relevance",
        limit: int = 10,
    ) -> list[dict]:
        """Search Avasara for opportunities (jobs, grants, bounties, internships, events, hackathons).

        Use when the user asks about open roles, funding, bounty programs, or events
        they could apply to. Returns up to 20 normalised hits with title, type, source,
        location, remote flag, reward, deadline, and a view_link.
        """
        ip = _client_ip(ctx)
        hashed = hash_ip(ip)

        try:
            bucket.consume(hashed)
        except RateLimited as e:
            raise RuntimeError(str(e))

        breadcrumb(query, type, location)
        # Fire-and-forget: telemetry write must not add latency to the tool response.
        # log_query_event is best-effort and swallows its own exceptions.
        asyncio.create_task(log_query_event(hashed, query, type, location))

        clamped_limit = max(1, min(20, limit))
        cache_key = (query or "", type or "", location or "", remote, sort_by, clamped_limit)
        cached = search_cache.get(cache_key)
        if cached is not None:
            return cached

        client = get_client()
        rows = await client.search_opportunities(
            query=query,
            type_=type,
            location=location,
            remote=remote,
            sort_by=sort_by,
            limit=clamped_limit,
        )
        normalized = [_normalize(r) for r in rows]
        # Skip caching empty results so a transient API error / 404 / cold cache
        # doesn't poison the next 60s of identical queries.
        if normalized:
            search_cache.set(cache_key, normalized)
        return normalized
