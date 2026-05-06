import asyncio
import logging
from typing import Annotated, Any, Literal
from urllib.parse import urlparse

from mcp.server.fastmcp import Context, FastMCP
from pydantic import Field

from app.clients.avasara_api import get_client
from app.core.cache import search_cache
from app.core.observability import breadcrumb, hash_ip, log_query_event
from app.core.rate_limit import RateLimited, bucket
from app.core.sanitize import sanitize_text, sanitize_title

logger = logging.getLogger(__name__)

REAL_OPPORTUNITY_TYPES = {
    "job",
    "internship",
    "freelance",
    "hackathon",
    "scholarship",
    "fellowship",
    "grant",
    "events",
    "other",
}
OPPORTUNITY_TYPE_ALIASES = {
    "bounty": "bounty",
    "bounties": "bounties",
    "event": "events",
    "project": "projects",
    "projects": "projects",
    "grants": "grants",
}

OpportunityType = Literal[
    "job",
    "internship",
    "freelance",
    "hackathon",
    "scholarship",
    "fellowship",
    "grant",
    "events",
    "other",
    "bounty",
    "bounties",
    "event",
    "project",
    "projects",
]
Deadline = Literal["day", "week", "month", "year"]
SortBy = Literal["relevance", "trending", "newest", "deadline"]
MAX_BATCH_QUERIES = 5
MAX_BATCH_QUERY_CHARS = 120

SAFE_OPPORTUNITY_FIELDS = [
    "id",
    "title",
    "description",
    "company_name",
    "company_logo",
    "opportunity_type",
    "platform_name",
    "location",
    "deadline",
    "reward_amount",
    "reward_type",
    "formatted_reward_amount",
    "currency",
    "time_commitment",
    "key_skills",
    "technical_skills",
    "details",
    "exclusive",
    "is_verified",
    "is_featured",
    "active",
    "created_at",
    "updated_at",
    "slug",
    "view_link",
]
TEXT_FIELDS = {
    "title",
    "description",
    "company_name",
    "opportunity_type",
    "platform_name",
    "location",
    "reward_type",
    "formatted_reward_amount",
    "currency",
    "time_commitment",
    "slug",
}


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        return sanitize_text(value)
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _sanitize_value(item) for key, item in value.items()}
    return value


def normalize_opportunity_type(type_: str | None) -> str | None:
    if not type_:
        return None

    normalized = type_.lower().strip()
    if normalized in REAL_OPPORTUNITY_TYPES:
        return normalized
    return OPPORTUNITY_TYPE_ALIASES.get(normalized)


def _normalize(opp: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for field in SAFE_OPPORTUNITY_FIELDS:
        value = opp.get(field)
        if field == "title":
            normalized[field] = sanitize_title(value)
        elif field in TEXT_FIELDS:
            normalized[field] = sanitize_text(value)
        elif field in {"key_skills", "technical_skills"}:
            normalized[field] = _sanitize_value(value or [])
        elif field == "details":
            normalized[field] = _sanitize_value(value)
        else:
            normalized[field] = value

    return normalized


def _slug_or_id_from_input(slug_or_id: str) -> str:
    parsed = urlparse(slug_or_id.strip())
    if parsed.scheme and parsed.netloc:
        parts = [part for part in parsed.path.split("/") if part]
        if "opportunities" in parts:
            idx = parts.index("opportunities")
            if idx + 1 < len(parts):
                return parts[idx + 1]
        if parts:
            return parts[-1]
    return slug_or_id.strip().strip("/")


def _client_ip(ctx: Context | None) -> str | None:
    if ctx is None:
        return None
    request = getattr(ctx, "request", None)
    if request is None:
        return None
    client = getattr(request, "client", None)
    return getattr(client, "host", None) if client else None


def _prepare_batch_queries(queries: list[str]) -> list[str]:
    prepared: list[str] = []
    seen: set[str] = set()

    for raw_query in queries:
        query = raw_query.strip()[:MAX_BATCH_QUERY_CHARS]
        if not query:
            continue

        key = query.casefold()
        if key in seen:
            continue

        prepared.append(query)
        seen.add(key)

        if len(prepared) == MAX_BATCH_QUERIES:
            break

    if not prepared:
        raise ValueError("queries must contain at least one non-empty query")

    return prepared


async def _search_avasara(
    *,
    query: str | None,
    type_: str | None,
    location: str | None,
    remote: bool,
    skills: list[str] | None,
    min_reward: float | None,
    max_reward: float | None,
    deadline: str | None,
    expired: bool,
    sort_by: str,
    currency: str | None,
    limit: int,
) -> list[dict[str, Any]]:
    clamped_limit = max(1, min(20, limit))
    cache_key = (
        query or "",
        type_ or "",
        location or "",
        remote,
        tuple(skills or []),
        min_reward,
        max_reward,
        deadline or "",
        expired,
        sort_by,
        currency or "",
        clamped_limit,
    )
    cached = search_cache.get(cache_key)
    if cached is not None:
        return cached

    client = get_client()
    rows = await client.search_opportunities(
        query=query,
        type_=type_,
        location=location,
        remote=remote,
        skills=skills,
        min_reward=min_reward,
        max_reward=max_reward,
        deadline=deadline,
        expired=expired,
        sort_by=sort_by,
        currency=currency,
        limit=clamped_limit,
    )
    normalized = [_normalize(r) for r in rows]
    # Skip caching empty results so a transient API error / 404 / cold cache
    # doesn't poison the next 60s of identical queries.
    if normalized:
        search_cache.set(cache_key, normalized)
    return normalized


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def search_opportunities(
        ctx: Context,
        query: Annotated[
            str | None,
            Field(description="Search text matched against title, description, company, and skills."),
        ] = None,
        type: Annotated[
            OpportunityType | None,
            Field(
                description=(
                    "Opportunity type or category. Supports job, internship, freelance, hackathon, "
                    "scholarship, fellowship, grant, events, other, plus aliases bounty, bounties, "
                    "event, project, and projects."
                )
            ),
        ] = None,
        location: Annotated[
            str | None,
            Field(description="Location text to match, such as India, Bengaluru, London, or remote."),
        ] = None,
        remote: Annotated[
            bool,
            Field(description="When true, only return remote or location-unspecified opportunities."),
        ] = False,
        skills: Annotated[
            list[str] | None,
            Field(description="Skills to match against extracted opportunity skills."),
        ] = None,
        min_reward: Annotated[
            float | None,
            Field(description="Minimum numeric reward amount in the stored opportunity currency."),
        ] = None,
        max_reward: Annotated[
            float | None,
            Field(description="Maximum numeric reward amount in the stored opportunity currency."),
        ] = None,
        deadline: Annotated[
            Deadline | None,
            Field(description="Deadline window: day, week, month, or year."),
        ] = None,
        expired: Annotated[
            bool,
            Field(description="When true, return expired opportunities instead of active/open ones."),
        ] = False,
        sort_by: Annotated[
            SortBy,
            Field(description="Sort criteria: relevance, trending, newest, or deadline."),
        ] = "relevance",
        currency: Annotated[
            str | None,
            Field(description="Preferred currency code for formatted reward conversion, such as usd or inr."),
        ] = None,
        limit: Annotated[
            int,
            Field(description="Maximum number of results to return. Clamped to the range 1 through 20."),
        ] = 10,
    ) -> list[dict[str, Any]]:
        """Search Avasara for opportunities with rich comparison fields."""
        ip = _client_ip(ctx)
        hashed = hash_ip(ip)

        try:
            bucket.consume(hashed)
        except RateLimited as e:
            raise RuntimeError(str(e))

        normalized_type = normalize_opportunity_type(type)
        breadcrumb(query, normalized_type, location)
        # Fire-and-forget: telemetry write must not add latency to the tool response.
        # log_query_event is best-effort and swallows its own exceptions.
        asyncio.create_task(log_query_event(hashed, query, normalized_type, location))

        return await _search_avasara(
            query=query,
            type_=normalized_type,
            location=location,
            remote=remote,
            skills=skills,
            min_reward=min_reward,
            max_reward=max_reward,
            deadline=deadline,
            expired=expired,
            sort_by=sort_by,
            currency=currency,
            limit=limit,
        )

    @mcp.tool()
    async def batch_search_opportunities(
        ctx: Context,
        queries: Annotated[
            list[str],
            Field(
                description=(
                    "Independent search texts to run in parallel. Executes up to 5 unique non-empty "
                    "queries after trimming each query to 120 characters."
                )
            ),
        ],
        type: Annotated[
            OpportunityType | None,
            Field(
                description=(
                    "Opportunity type or category shared by every query. Supports job, internship, "
                    "freelance, hackathon, scholarship, fellowship, grant, events, other, plus aliases "
                    "bounty, bounties, event, project, and projects."
                )
            ),
        ] = None,
        location: Annotated[
            str | None,
            Field(description="Location text shared by every query, such as India, Bengaluru, London, or remote."),
        ] = None,
        remote: Annotated[
            bool,
            Field(description="When true, only return remote or location-unspecified opportunities."),
        ] = False,
        skills: Annotated[
            list[str] | None,
            Field(description="Skills to match against extracted opportunity skills for every query."),
        ] = None,
        limit_per_query: Annotated[
            int,
            Field(description="Maximum results per query. Clamped to the range 1 through 10."),
        ] = 5,
    ) -> dict[str, list[dict[str, Any]]]:
        """Run a small read-only batch of Avasara opportunity searches grouped by query."""
        ip = _client_ip(ctx)
        hashed = hash_ip(ip)

        try:
            bucket.consume(hashed)
        except RateLimited as e:
            raise RuntimeError(str(e))

        prepared_queries = _prepare_batch_queries(queries)
        normalized_type = normalize_opportunity_type(type)
        clamped_limit = max(1, min(10, limit_per_query))

        for prepared_query in prepared_queries:
            breadcrumb(prepared_query, normalized_type, location)
            asyncio.create_task(log_query_event(hashed, prepared_query, normalized_type, location))

        results = await asyncio.gather(
            *[
                _search_avasara(
                    query=prepared_query,
                    type_=normalized_type,
                    location=location,
                    remote=remote,
                    skills=skills,
                    min_reward=None,
                    max_reward=None,
                    deadline=None,
                    expired=False,
                    sort_by="relevance",
                    currency=None,
                    limit=clamped_limit,
                )
                for prepared_query in prepared_queries
            ]
        )

        return {
            "results_by_query": [
                {"query": prepared_query, "results": query_results}
                for prepared_query, query_results in zip(prepared_queries, results, strict=True)
            ]
        }

    @mcp.tool()
    async def get_opportunity(
        ctx: Context,
        slug_or_id: Annotated[
            str,
            Field(description="Opportunity id, slug, or public Avasara view_link from a search result."),
        ],
    ) -> dict[str, Any] | None:
        """Fetch one opportunity by id, slug, or view_link for full inspection."""
        ip = _client_ip(ctx)
        hashed = hash_ip(ip)
        try:
            bucket.consume(hashed)
        except RateLimited as e:
            raise RuntimeError(str(e))

        lookup = _slug_or_id_from_input(slug_or_id)
        if not lookup:
            raise ValueError("slug_or_id cannot be empty")

        client = get_client()
        row = await client.get_opportunity(lookup)
        return _normalize(row) if row else None
