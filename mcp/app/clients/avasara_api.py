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
        sort_by: str = "relevance",
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "page": 1,
            "size": max(1, min(20, limit)),
            "sort_by": sort_by,
            "remote": str(remote).lower(),
        }
        if query:
            params["q"] = query
        if type_:
            params["type"] = type_
        if location:
            params["location"] = location

        try:
            resp = await self._client.get("/opportunities/search", params=params)
            resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.warning("avasara /opportunity/search failed: %s", e)
            return []

        body = resp.json()
        page = (body or {}).get("data") or {}
        return page.get("data") or []

    async def aclose(self) -> None:
        await self._client.aclose()


client: AvasaraAPIClient | None = None


def get_client() -> AvasaraAPIClient:
    global client
    if client is None:
        client = AvasaraAPIClient()
    return client
