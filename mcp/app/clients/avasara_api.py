import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = httpx.Timeout(8.0, connect=2.0)


class AvasaraAPIClient:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or os.getenv("AVASARA_API_BASE_URL", "http://api:8000")).rstrip("/")
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=DEFAULT_TIMEOUT)

    async def search_opportunities(
        self,
        *,
        query: str | None = None,
        type_: str | None = None,
        location: str | None = None,
        remote: bool = False,
        skills: list[str] | None = None,
        min_reward: float | None = None,
        max_reward: float | None = None,
        deadline: str | None = None,
        expired: bool = False,
        sort_by: str = "relevance",
        currency: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "page": 1,
            "size": max(1, min(20, limit)),
            "sort_by": sort_by,
            "remote": str(remote).lower(),
            "expired": str(expired).lower(),
        }
        if query:
            params["q"] = query
        if type_:
            params["type"] = type_
        if location:
            params["location"] = location
        if skills:
            params["skills"] = skills
        if min_reward is not None:
            params["min_reward"] = min_reward
        if max_reward is not None:
            params["max_reward"] = max_reward
        if deadline:
            params["deadline"] = deadline
        if currency:
            params["currency"] = currency

        try:
            resp = await self._client.get("/opportunities/search", params=params)
            resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.warning("avasara /opportunities/search failed: %s", e)
            return []

        body = resp.json()
        page = (body or {}).get("data") or {}
        return page.get("data") or []

    async def get_opportunity(self, slug_or_id: str) -> dict[str, Any] | None:
        try:
            resp = await self._client.get(f"/opportunities/{slug_or_id}")
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            logger.warning("avasara /opportunities/%s failed: %s", slug_or_id, e)
            return None
        except httpx.HTTPError as e:
            logger.warning("avasara /opportunities/%s failed: %s", slug_or_id, e)
            return None

        body = resp.json()
        return (body or {}).get("data")

    async def aclose(self) -> None:
        await self._client.aclose()


client: AvasaraAPIClient | None = None


def get_client() -> AvasaraAPIClient:
    global client
    if client is None:
        client = AvasaraAPIClient()
    return client
