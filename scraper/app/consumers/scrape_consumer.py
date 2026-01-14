"""
Scrape consumer - processes scrape requests from the queue.
"""

import logging
from typing import Any

from shared.queues import ScrapeResourceHubPayload

logger = logging.getLogger(__name__)


class ScrapeConsumer:
    """Consumer for scrape.resource_hub queue."""
    
    def __init__(self):
        self._resource_hub_registry: dict[str, type] = {}
        self._register_resource_hubs()
    
    def _register_resource_hubs(self):
        """Register all available resource hubs."""
        from app.platforms.superteam import SuperteamBountyListingResourceHub
        from app.platforms.luma import LumaCalendarResourceHub
        from app.platforms.karma import KarmaGrantsResourceHub
        
        self._resource_hub_registry = {
            "superteam": SuperteamBountyListingResourceHub,
            "luma": LumaCalendarResourceHub,
            "karma": KarmaGrantsResourceHub,
        }
        logger.info(f"Registered {len(self._resource_hub_registry)} resource hubs")
    
    async def process_message(self, message: dict[str, Any]):
        """Process a scrape request message.
        
        Args:
            message: Raw message from the queue
        """
        try:
            payload = ScrapeResourceHubPayload(**message)
            logger.info(
                f"📥 Processing scrape request | "
                f"Platform: {payload.platform_name} | "
                f"Hub: {payload.resource_hub_name} | "
                f"Triggered by: {payload.triggered_by}"
            )
            
            # Get the resource hub class
            resource_hub_class = self._resource_hub_registry.get(payload.platform_name.lower())
            if not resource_hub_class:
                logger.error(f"Unknown platform: {payload.platform_name}")
                return
            
            # Execute the scrape using shared pipeline
            from app.service.pipeline import execute_scrape_pipeline
            await execute_scrape_pipeline(
                resource_hub_class=resource_hub_class,
                platform_name=payload.platform_name,
                triggered_by="consumer"
            )
            
        except Exception as e:
            logger.error(f"Error processing scrape message: {e}", exc_info=True)
            raise
