import logging
import asyncio
from typing import Dict, Any

from platforms.superteam.superteam_bounty_listing import SuperteamBountyListingResourceHub
from platforms.luma.luma_calendar import LumaCalendarResourceHub
from platforms.karma.karma_grants import KarmaGrantsResourceHub
from shared.queues import ScrapeResourceHubPayload, RankOpportunityPayload
from shared.events import RANK_OPPORTUNITY
from infra.rabbitmq import RabbitMQClient

logger = logging.getLogger(__name__)


class ScrapeConsumer:
    """Consumer for scrape.resource_hub queue"""
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
        self.resource_hubs = {
            "superteam": SuperteamBountyListingResourceHub,
            "luma": LumaCalendarResourceHub,
            "karma": KarmaGrantsResourceHub,
        }
    
    async def process_message(self, message: Dict[str, Any]):
        """Process scrape message"""
        try:
            payload = ScrapeResourceHubPayload(**message)
            logger.info(f"Processing scrape request: {payload.platform_name} - {payload.resource_hub_name}")
            
            # Get resource hub class
            resource_hub_class = self.resource_hubs.get(payload.platform_name.lower())
            if not resource_hub_class:
                logger.error(f"Unknown platform: {payload.platform_name}")
                return
            
            # Instantiate resource hub
            resource_hub = resource_hub_class()
            
            # Fetch raw data
            logger.info(f"Fetching from {payload.platform_name}...")
            raw_opportunities = resource_hub.fetch()
            logger.info(f"Fetched {len(raw_opportunities)} raw opportunities")
            
            # Remove existing opportunities (deduplication)
            logger.info("Removing existing opportunities...")
            new_opportunities = await resource_hub.remove_existing_opportunities()
            logger.info(f"After deduplication: {len(new_opportunities)} new opportunities")
            
            if not new_opportunities:
                logger.info("No new opportunities to process")
                return
            
            # Generate OpportunitySchema objects using LLM
            logger.info("Generating opportunity schemas with LLM...")
            opportunity_schemas = await resource_hub.generate_opportunity()
            
            if not opportunity_schemas:
                logger.warning("No opportunity schemas generated")
                return
            
            logger.info(f"Generated {len(opportunity_schemas)} opportunity schemas")
            
            # Save to database and publish to rank queue
            saved_count = 0
            for opp_schema in opportunity_schemas:
                try:
                    # Save to database
                    opportunity = await resource_hub.opportunity_repository.create_or_update_opportunity(
                        opp_schema.model_dump()
                    )
                    saved_count += 1
                    
                    # Publish to rank queue
                    rank_payload = RankOpportunityPayload(
                        opportunity_id=opportunity.id,
                        platform_name=payload.platform_name,
                        opportunity_type=opportunity.opportunity_type,
                        triggered_by="scraper"
                    )
                    await self.rabbitmq.publish(
                        routing_key=RANK_OPPORTUNITY,
                        body=rank_payload.model_dump()
                    )
                    logger.debug(f"Published rank message for opportunity {opportunity.id}")
                    
                except Exception as e:
                    logger.error(f"Error processing opportunity: {e}", exc_info=True)
                    continue
            
            logger.info(
                f"✅ Scrape complete: {saved_count}/{len(opportunity_schemas)} "
                f"opportunities saved and queued for ranking"
            )
            
        except Exception as e:
            logger.error(f"Error processing scrape message: {e}", exc_info=True)
            raise
