"""
Opportunity service for the scraper.

Handles saving opportunities to the database.
"""

import logging
from typing import List

from shared.schemas.opportunity import OpportunitySchema
from app.repository.opportunity import OpportunityRepository

logger = logging.getLogger(__name__)


class OpportunityService:
    """Service for managing opportunities."""
    
    def __init__(self):
        self.repository = OpportunityRepository()
    
    async def save_multiple(self, opportunities: List[OpportunitySchema]) -> List[OpportunitySchema]:
        """Save multiple opportunities to the database.
        
        Args:
            opportunities: List of opportunity schemas to save
            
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
            except Exception as e:
                logger.warning(f"Failed to save opportunity {opp.title}: {e}")
                continue
        
        logger.info(f"Saved {len(saved)}/{len(opportunities)} opportunities")
        return saved
