"""
Service for reading precomputed user rankings.
"""

import logging
from typing import List, Optional, cast
from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.opportunity import OpportunitySchema
from app.repository.ranking import RankingRepository
from app.repository.opportunity import OpportunityRepository
from app.service.opportunity.data import OpportunityService
from shared.constants.timestamp import utc_now
from infra.config import config

logger = logging.getLogger(__name__)


class RankingReadService:
    """Service for reading precomputed user rankings."""
    
    def __init__(self):
        self.ranking_repo = RankingRepository()
        self.opportunity_repo = OpportunityRepository()
        self.opportunity_service = OpportunityService()
    
    async def get_user_ranked_opportunities(
        self,
        user_id: str,
        limit: int = config.RANKING_RECENT_OPPORTUNITIES_LIMIT,
        session: AsyncSession | None = None
    ) -> Optional[List[OpportunitySchema]]:
        """
        Get precomputed ranked opportunities for a user.
        
        Args:
            user_id: User ID
            limit: Maximum number of opportunities to return
            session: Optional database session
            
        Returns:
            List of ranked opportunities if ranking exists, None if no ranking found
        """
        try:
            # Check if ranking exists
            snapshot = await self.ranking_repo.get_user_ranking_snapshot(user_id, session)
            if not snapshot:
                logger.debug(f"No ranking snapshot found for user {user_id}")
                return None
            
            # Get ranked opportunity IDs
            rankings = await self.ranking_repo.get_user_ranked_opportunities(
                user_id, limit, session
            )
            
            if not rankings:
                logger.debug(f"No ranked opportunities found for user {user_id}")
                return []
            
            # Optimized: Fetch all opportunities in bulk
            opportunity_ids = [cast(int, r.opportunity_id) for r in rankings]
            opportunities = await self.opportunity_service.get_multiple(opportunity_ids, session=session)
            
            # Create a lookup map for quick access while maintaining order
            opp_map = {opp.id: opp for opp in opportunities}
            
            ordered_opportunities = []
            for ranking in rankings:
                opp_id = cast(int, ranking.opportunity_id)
                opp_schema = opp_map.get(opp_id)
                
                if opp_schema:
                    # Apply the ranking score to the schema (used for debugging/tracking)
                    setattr(opp_schema, "_ranking_score", cast(float, ranking.score))
                    ordered_opportunities.append(opp_schema)
                else:
                    logger.warning(f"Opportunity {opp_id} in rankings not found in database")

            logger.info(f"Retrieved {len(ordered_opportunities)} ranked opportunities for user {user_id}")
            return ordered_opportunities
            
        except Exception as e:
            logger.error(f"Error getting ranked opportunities for user {user_id}: {e}", exc_info=True)
            return None
    
    async def has_recent_ranking(
        self,
        user_id: str,
        max_age_minutes: int = 60,
        session: AsyncSession | None = None
    ) -> bool:
        """
        Check if user has a recent ranking.
        
        Args:
            user_id: User ID
            max_age_minutes: Maximum age of ranking in minutes
            session: Optional database session
            
        Returns:
            True if user has recent ranking, False otherwise
        """
        try:
            snapshot = await self.ranking_repo.get_user_ranking_snapshot(user_id, session)
            if not snapshot:
                return False
            
            from datetime import datetime, timedelta
            max_age = timedelta(minutes=max_age_minutes)
            age = utc_now() - snapshot.last_computed_at
            
            return cast(bool, age <= max_age)
            
        except Exception as e:
            logger.error(f"Error checking ranking age for user {user_id}: {e}")
            return False
