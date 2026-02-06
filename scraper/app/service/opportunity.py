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
from app.service.deduplication import DeduplicationService

logger = logging.getLogger(__name__)


class OpportunityService:
    """Service for managing opportunities."""
    
    def __init__(self):
        self.repository = OpportunityRepository()
        self.rabbitmq = RabbitMQClient()
        self.deduplication = DeduplicationService()
    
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
                # Cross-platform de-duplication check
                await self._handle_deduplication(opp)

                result = await self.repository.create(opp)
                saved.append(result)
                
                # Trigger ranking for new opportunity, but only if not archived
                if result.id and not result.is_archived:
                    await self._trigger_ranking(result.id, platform_name, result.opportunity_type)
                elif result.is_archived:
                    logger.debug(f"Skipping ranking for archived opportunity {result.id}")
                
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

    async def _handle_deduplication(self, opp: OpportunitySchema) -> None:
        """Handle cross-platform de-duplication for an opportunity.
        
        Args:
            opp: The opportunity to check for duplicates
        """
        if not opp.company_name:
            return

        try:
            potential_matches = await self.repository.get_active_by_company(opp.company_name)
            is_dup, original_id, score = await self.deduplication.find_duplicate(opp, potential_matches)
            
            if is_dup:
                opp.is_archived = True
                opp.duplicate_of_id = original_id
                opp.duplicate_score = score
                logger.info(f"Marked '{opp.title}' as duplicate of {original_id} (score: {score})")
        except Exception as e:
            logger.error(f"Error during de-duplication check for '{opp.title}': {e}")
            # Continue even if deduplication fails - better to have a duplicate than lose data
            pass
