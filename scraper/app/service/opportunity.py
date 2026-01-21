"""
Opportunity service for the scraper.

Handles saving opportunities to the database and triggering ranking.
"""

import logging
from typing import List

from shared.schemas.opportunity import OpportunitySchema
from shared.queues import RankOpportunityPayload
from shared.events import RANK_OPPORTUNITY
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage
from app.repository.opportunity import OpportunityRepository

logger = logging.getLogger(__name__)


class OpportunityService:
    """Service for managing opportunities."""
    
    def __init__(self):
        self.repository = OpportunityRepository()
        self.rabbitmq = RabbitMQClient()
    
    async def save_multiple(
        self, 
        opportunities: List[OpportunitySchema],
        platform_name: str = "unknown"
    ) -> List[OpportunitySchema]:
        """Save multiple opportunities to the database and trigger ranking.
        
        Args:
            opportunities: List of opportunity schemas to save
            platform_name: Name of the platform where opportunities were scraped
            
        Returns:
            List of saved opportunities with IDs
        """
        if not opportunities:
            return []
        
        saved = []
        for opp in opportunities:
            try:
                result = await self.repository.create(opp)
                saved.append(result)
                
                # Trigger ranking for new opportunity
                if result.id:
                    await self._trigger_ranking(result.id, platform_name, result.opportunity_type)
                
            except Exception as e:
                logger.warning(f"Failed to save opportunity {opp.title}: {e}")
                continue
        
        logger.info(f"Saved {len(saved)}/{len(opportunities)} opportunities from {platform_name}")
        return saved
    
    async def _trigger_ranking(self, opportunity_id: int, platform_name: str, opportunity_type: str) -> None:
        """Trigger ranking computation for a new opportunity.
        
        Args:
            opportunity_id: ID of the new opportunity
            platform_name: Platform where opportunity was found
        """
        try:
            payload = RankOpportunityPayload(
                opportunity_id=opportunity_id,
                platform_name=platform_name,
                opportunity_type=opportunity_type
            )
            
            message = RabbitMQMessage(
                body=payload.model_dump(),
                routing_key=RANK_OPPORTUNITY
            )
            
            await self.rabbitmq.publish(message)
            logger.debug(f"Triggered ranking for opportunity {opportunity_id} from {platform_name}")
            
        except Exception as e:
            logger.error(f"Failed to trigger ranking for opportunity {opportunity_id}: {e}")
            # Don't raise - ranking failure shouldn't break scraping
