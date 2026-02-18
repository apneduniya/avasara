"""
Background jobs for the scraper scheduler.
"""

import asyncio
import logging

from core.resource_hub import ResourceHub

from app.service.pipeline import execute_scrape_pipeline

logger = logging.getLogger(__name__)


def create_resource_hub_background_job(platform_name: str, resource_hub: ResourceHub) -> None:
    """Create and run a background job for a resource hub.
    
    This function is called by APScheduler and runs the async scraping job.
    
    Args:
        platform_name: The name of the platform
        resource_hub: The resource hub instance to run
    """
    logger.info(f"🔄 Starting scheduled job for {platform_name}")
    
    try:
        # APScheduler runs this in a thread pool executor.
        # Use asyncio.run() to create a fresh event loop for this thread and run the async task.
        asyncio.run(_run_resource_hub(platform_name, resource_hub))
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully - don't log as error
        logger.info(f"⏹️  Scheduled job interrupted | Platform: {platform_name}")
        raise  # Re-raise to allow scheduler to handle it
    except asyncio.CancelledError:
        # Handle task cancellation gracefully
        logger.info(f"⏹️  Scheduled job cancelled | Platform: {platform_name}")
    except Exception as e:
        logger.error(
            f"❌ Scheduled job failed | Platform: {platform_name} | "
            f"Error: {e}",
            exc_info=True
        )


async def _run_resource_hub(platform_name: str, resource_hub: ResourceHub) -> None:
    """Run the resource hub scraping job using shared pipeline.
    
    Args:
        platform_name: The name of the platform
        resource_hub: The resource hub instance to run
    """
    try:
        await execute_scrape_pipeline(
            resource_hub=resource_hub,
            platform_name=platform_name,
            triggered_by="scheduler"
        )
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        logger.info(f"⏹️  Pipeline interrupted | Platform: {platform_name}")
        raise
    except asyncio.CancelledError:
        # Handle task cancellation
        logger.info(f"⏹️  Pipeline cancelled | Platform: {platform_name}")
        raise
    except Exception as e:
        logger.error(
            f"❌ Resource hub job failed | Platform: {platform_name} | "
            f"Error: {e}",
            exc_info=True
        )
        raise
