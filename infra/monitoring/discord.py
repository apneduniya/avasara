import logging
import aiohttp
from typing import Any, Optional
from infra.config import config
import asyncio

logger = logging.getLogger(__name__)


class DiscordWebhookClient:
    """
    Lean, generic Discord Webhook Client.
    Pure infrastructure: only handles HTTP communication with Discord.
    """
    
    def __init__(self, session: Optional[aiohttp.ClientSession] = None):
        self._session = session
        self.webhook_url = getattr(config, "DISCORD_MONITORING_WEBHOOK_URL", None)

    async def _get_session(self) -> aiohttp.ClientSession:
        try:
            # Check if we have a running loop
            asyncio.get_running_loop()
        except RuntimeError:
            # No running loop, we shouldn't be here in an async client
            logger.error("Attempted to get aiohttp session without a running event loop")
            raise

        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def send_payload(self, payload: dict[str, Any]) -> bool:
        """Send a raw payload to the Discord webhook."""
        if not self.webhook_url:
            logger.debug("Discord Monitoring Webhook URL not configured. Skipping.")
            return False

        session = await self._get_session()
        try:
            async with session.post(self.webhook_url, json=payload) as response:
                if response.status in (200, 204):
                    return True
                logger.error(f"Discord Webhook failed: {response.status} - {await response.text()}")
                return False
        except Exception as e:
            logger.error(f"Error sending Discord Webhook: {e}")
            return False

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()


discord_webhook_client = DiscordWebhookClient()
