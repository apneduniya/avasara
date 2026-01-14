"""
Shared scraping pipeline.

Contains the core scraping logic used by both the consumer and scheduler.
"""

import logging
from typing import Type, List, Optional

from shared.schemas.opportunity import OpportunitySchema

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
    resource_hub_class: Type,
    platform_name: str,
    triggered_by: str = "unknown"
) -> List[OpportunitySchema]:
    """
    Execute the complete scraping pipeline for a resource hub.
    
    This is the single source of truth for the scraping logic, used by both:
    - ScrapeConsumer (queue-triggered)
    - Scheduler jobs (time-triggered)
    
    Pipeline steps:
    1. Instantiate resource hub
    2. Fetch raw data from platform
    3. Remove duplicates
    4. Generate opportunities via LLM
    5. Save to database
    6. Publish ranking events
    
    Args:
        resource_hub_class: The resource hub class to instantiate
        platform_name: Name of the platform (for logging)
        triggered_by: Who triggered this scrape (consumer/scheduler)
        
    Returns:
        List of saved opportunities
    """
    saved_opportunities: List[OpportunitySchema] = []
    
    try:
        # 1. Instantiate resource hub
        resource_hub = resource_hub_class()
        
        # 2. Fetch raw data
        logger.info(f"📥 Fetching data from {platform_name}...")
        resource_hub.fetch()
        
        # 3. Remove duplicates
        logger.info(f"🔍 Checking for duplicates...")
        await resource_hub.remove_existing_opportunities()
        
        # 4. Generate opportunities via LLM
        logger.info(f"🤖 Generating opportunities via LLM...")
        opportunities = await resource_hub.generate_opportunity()
        
        if not opportunities:
            logger.info(f"No new opportunities from {platform_name}")
            return []
        
        # 5. Save to database
        from app.service.opportunity import OpportunityService
        opportunity_service = OpportunityService()
        saved_opportunities = await opportunity_service.save_multiple(opportunities)
        
        logger.info(f"💾 Saved {len(saved_opportunities)} opportunities to database")
        
        # 6. Publish ranking events
        await _publish_ranking_events(saved_opportunities, platform_name, triggered_by)
        
        logger.info(
            f"✅ Scrape complete | Platform: {platform_name} | "
            f"Triggered by: {triggered_by} | "
            f"New opportunities: {len(saved_opportunities)}"
        )
        
        return saved_opportunities
        
    except Exception as e:
        logger.error(
            f"❌ Scrape failed | Platform: {platform_name} | "
            f"Triggered by: {triggered_by} | Error: {e}",
            exc_info=True
        )
        raise


async def _publish_ranking_events(
    opportunities: List[OpportunitySchema],
    platform_name: str,
    triggered_by: str
) -> None:
    """Publish ranking events for saved opportunities.
    
    Args:
        opportunities: List of saved opportunities
        platform_name: Platform name for the payload
        triggered_by: Source of the scrape
    """
    from shared.events import RANK_OPPORTUNITY
    from shared.queues import RankOpportunityPayload
    from infra.rabbitmq import RabbitMQMessage
    
    rabbitmq = get_rabbitmq_client()
    published_count = 0
    
    for opp in opportunities:
        if opp.id:
            payload = RankOpportunityPayload(
                opportunity_id=opp.id,
                platform_name=platform_name,
                opportunity_type=opp.opportunity_type,
                triggered_by=triggered_by
            )
            await rabbitmq.publish(
                RabbitMQMessage(
                    body=payload.model_dump(),
                    routing_key=RANK_OPPORTUNITY
                )
            )
            published_count += 1
    
    logger.info(f"📤 Published {published_count} ranking events")
