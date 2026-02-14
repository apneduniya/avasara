"""
Scrape consumer - processes scrape requests from the queue.
"""

import logging
from typing import Any

from app.core.resource_hub import ResourceHub
from shared.queues import ScrapeResourceHubPayload

from app.service.pipeline import execute_scrape_pipeline

logger = logging.getLogger(__name__)


class ScrapeConsumer:
    """Consumer for scrape.resource_hub queue."""
    
    def __init__(self):
        self._resource_hub_registry: dict[str, ResourceHub] = {}
    
    def register_resource_hub(self, platform_name: str, resource_hub: ResourceHub) -> None:
        """Register a resource hub for the consumer.
        
        Args:
            platform_name: Platform name
            resource_hub: Resource hub instance to register
        """
        self._resource_hub_registry[platform_name] = resource_hub
        logger.info(f"✅ Resource Hub Registered | Platform: {platform_name} | "
            f"Total: {len(self._resource_hub_registry)}")
    
    async def process_message(self, message: dict[str, Any]) -> None:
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
            resource_hub = self._resource_hub_registry.get(payload.platform_name.lower())
            if not resource_hub:
                logger.error(f"Unknown platform: {payload.platform_name}")
                return
            
            # Execute the scrape using shared pipeline
            await execute_scrape_pipeline(
                resource_hub=resource_hub,
                platform_name=payload.platform_name,
                triggered_by="consumer"
            )
            
        except Exception as e:
            logger.error(f"Error processing scrape message: {e}", exc_info=True)
            raise
