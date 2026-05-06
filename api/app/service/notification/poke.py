import logging
from typing import Any
from uuid import uuid4

import httpx

from infra.config import config

logger = logging.getLogger(__name__)


class PokeAPIError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class PokeAPIClient:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or config.POKE_API_BASE_URL).rstrip("/")
        self.timeout = httpx.Timeout(8.0, connect=2.0)

    async def send_api_message(
        self,
        *,
        api_key: str,
        payload: dict[str, Any],
    ) -> bool:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                response = await client.post("/inbound/api-message", headers=headers, json=payload)
        except httpx.TimeoutException as e:
            raise PokeAPIError("Poke API request timed out") from e
        except httpx.HTTPError as e:
            raise PokeAPIError("Poke API request failed") from e

        if response.status_code in {401, 403}:
            raise PokeAPIError("Poke API key was rejected", status_code=response.status_code)
        if response.status_code == 429:
            raise PokeAPIError("Poke API rate limit reached", status_code=response.status_code)
        if response.status_code >= 400:
            raise PokeAPIError(f"Poke API returned HTTP {response.status_code}", status_code=response.status_code)

        body = response.json() if response.content else {}
        if isinstance(body, dict) and body.get("success") is False:
            raise PokeAPIError("Poke API reported unsuccessful delivery", status_code=response.status_code)

        return True

    async def send_connect_test_message(self, *, api_key: str) -> bool:
        return await self.send_api_message(
            api_key=api_key,
            payload={
                "message": (
                    "Avasara is now connected to your Poke and will push instant "
                    "high-fit opportunity alerts here. "
                    "Send me a short confirmation in one or two sentences, and "
                    f"tell me to start the Avasara recipe at {config.POKE_RECIPE_URL} "
                    "to get going."
                ),
                "source": "avasara_connect",
                "notification_id": str(uuid4()),
            },
        )
