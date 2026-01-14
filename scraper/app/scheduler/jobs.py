"""
Background jobs for the scraper scheduler.
"""

import asyncio
import logging
from typing import Type

logger = logging.getLogger(__name__)


def create_resource_hub_background_job(resource_hub_class: Type) -> None:
    """Create and run a background job for a resource hub.
    
    This function is called by APScheduler and runs the async scraping job.
    
    Args:
        resource_hub_class: The resource hub class to run
    """
    logger.info(f"🔄 Starting scheduled job for {resource_hub_class.__name__}")
    
    try:
        # APScheduler runs this in a thread pool executor.
        # Use asyncio.run() to create a fresh event loop for this thread and run the async task.
        asyncio.run(_run_resource_hub(resource_hub_class))
    except Exception as e:
        logger.error(
            f"❌ Scheduled job failed | Hub: {resource_hub_class.__name__} | "
            f"Error: {e}",
            exc_info=True
        )


async def _run_resource_hub(resource_hub_class: Type) -> None:
    """Run the resource hub scraping job using shared pipeline.
    
    Args:
        resource_hub_class: The resource hub class to run
    """
    from app.service.pipeline import execute_scrape_pipeline
    
    # Get platform name from the class
    platform_name = getattr(resource_hub_class, 'platform_name', resource_hub_class.__name__)
    
    try:
        await execute_scrape_pipeline(
            resource_hub_class=resource_hub_class,
            platform_name=platform_name,
            triggered_by="scheduler"
        )
    except Exception as e:
        logger.error(
            f"❌ Resource hub job failed | Hub: {resource_hub_class.__name__} | "
            f"Error: {e}",
            exc_info=True
        )
        raise
