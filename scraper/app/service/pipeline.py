"""
Shared scraping pipeline.

Contains the core scraping logic used by both the consumer and scheduler.
"""

import logging
from typing import List
import time

from core.resource_hub import ResourceHub
from shared.schemas.opportunity import OpportunitySchema
from app.service.opportunity import OpportunityService
from app.service.monitoring import ScraperMonitor


logger = logging.getLogger(__name__)

# Singleton RabbitMQ client
_rabbitmq_client = None


def get_rabbitmq_client():
    """Get singleton RabbitMQ client instance."""
    global _rabbitmq_client
    if _rabbitmq_client is None:
        from infra.rabbitmq import RabbitMQClient
        _rabbitmq_client = RabbitMQClient()
    return _rabbitmq_client


async def execute_scrape_pipeline(
    resource_hub: ResourceHub,
    platform_name: str,
    triggered_by: str = "unknown"
) -> List[OpportunitySchema]:
    """
    Execute the complete scraping pipeline for a resource hub.
    
    This is the single source of truth for the scraping logic, used by both:
    - ScrapeConsumer (queue-triggered)
    - Scheduler jobs (time-triggered)
    
    Pipeline steps:
    1. Fetch raw data from platform
    2. Remove duplicates
    3. Generate opportunities via LLM
    4. Save to database
    5. Publish ranking events
    
    Args:
        resource_hub: The resource hub instance to use
        platform_name: Name of the platform (for logging)
        triggered_by: Who triggered this scrape (consumer/scheduler)
        
    Returns:
        List of saved opportunities
    """
    start_time = time.time()
    saved_opportunities: List[OpportunitySchema] = []
    
    try:
        # 1. Fetch raw data
        logger.info(f"📥 Fetching data from {platform_name}...")
        resource_hub.fetch()
        
        # 2. Remove duplicates
        logger.info(f"🔍 Checking for duplicates...")
        await resource_hub.remove_existing_opportunities()
        
        # 3. Generate opportunities via LLM
        logger.info(f"🤖 Generating opportunities via LLM...")
        generation_result = await resource_hub.generate_opportunity()
        
        if not generation_result:
            logger.info(f"No new opportunities from {platform_name}")
            return []
        
        opportunities, metrics = generation_result
        
        # 4. Save to database and trigger ranking
        opportunity_service = OpportunityService()
        saved_opportunities = await opportunity_service.save_multiple(opportunities, platform_name)
        
        # Calculate duration
        duration_seconds = time.time() - start_time
        duration_str = f"{duration_seconds:.1f}s"

        # Send Discord notification for Scraper Summary
        try:
            new_count = len([o for o in saved_opportunities if not getattr(o, 'is_archived', False)])
            dup_count = len([o for o in saved_opportunities if getattr(o, 'is_archived', False)])
            await ScraperMonitor.notify_scraper_summary(
                platform=platform_name,
                new_count=new_count,
                dup_count=dup_count,
                duration=duration_str,
                metrics=metrics
            )
        except Exception as discord_err:
            logger.warning(f"Failed to send Discord notification for scraper summary: {discord_err}")

        logger.info(f"💾 Saved {len(saved_opportunities)} opportunities to database")
        
        logger.info(
            f"✅ Scrape complete | Platform: {platform_name} | "
            f"Triggered by: {triggered_by} | "
            f"New opportunities: {len(saved_opportunities)}"
        )
        
        return saved_opportunities
        
    except Exception as e:
        # Send Discord notification for Scraper Death
        try:
            await ScraperMonitor.notify_scraper_death(platform_name, str(e))
        except Exception as discord_err:
            logger.warning(f"Failed to send Discord notification for scraper death: {discord_err}")

        logger.error(
            f"❌ Scrape failed | Platform: {platform_name} | "
            f"Triggered by: {triggered_by} | Error: {e}",
            exc_info=True
        )
        raise
