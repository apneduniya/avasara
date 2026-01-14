"""
Cold start service for new users.

Provides trending opportunities when users have insufficient profile data
(< 3 skills or profile < 7 days old).
"""

import typing as t
from typing import List, Optional
from datetime import datetime, timezone, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from shared.schemas.opportunity import OpportunitySchema
from app.repository.opportunity import OpportunityRepository
from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from shared.models.core.pageable import PageRequestSchema
from shared.utils.opportunity_link import get_custom_opportunity_link


class ColdStartService:
    """
    Service for handling cold start problem - new users with insufficient data.
    
    Returns trending opportunities (most viewed/clicked in past 7 days)
    when user profile is incomplete.
    """
    
    def __init__(self):
        self.opportunity_repository = OpportunityRepository()
        self.interaction_repository = UserOpportunityInteractionRepository()
        logger.debug("Initialized ColdStartService")
    
    def is_cold_start_user(self, user_skills: List[str], profile_created_at: Optional[datetime] = None) -> bool:
        """
        Determine if a user is in "cold start" state.
        
        Args:
            user_skills: List of user's skills
            profile_created_at: When the user profile was created (optional)
            
        Returns:
            True if user is in cold start state (< 3 skills or profile < 7 days old)
        """
        # Check skill count
        if len(user_skills) < 3:
            logger.debug(f"Cold start detected: user has {len(user_skills)} skills (< 3)")
            return True
        
        # Check profile age if provided
        if profile_created_at:
            age_days = (datetime.now(timezone.utc) - profile_created_at).days
            if age_days < 7:
                logger.debug(f"Cold start detected: profile is {age_days} days old (< 7)")
                return True
        
        return False
    
    async def get_trending_opportunities(
        self,
        limit: int = 10,
        days_back: int = 7,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """
        Get trending opportunities based on user interactions.
        
        Trending = most viewed/clicked opportunities in the past N days.
        
        Args:
            limit: Maximum number of opportunities to return
            days_back: Number of days to look back for trending data
            
        Returns:
            List of trending opportunities
        """
        logger.info(f"Fetching trending opportunities (limit: {limit}, days_back: {days_back})")
        
        try:
            # Calculate date threshold
            threshold_date = datetime.now(timezone.utc) - timedelta(days=days_back)
            
            # Get opportunities with most interactions in the past N days
            # We'll use a simple approach: get opportunities sorted by interaction count
            trending_opportunities = await self._get_trending_by_interactions(
                threshold_date,
                limit
            )
            
            logger.info(f"Found {len(trending_opportunities)} trending opportunities")
            return trending_opportunities
            
        except Exception as e:
            logger.error(f"Error fetching trending opportunities: {e}", exc_info=True)
            # Fallback: return recent opportunities
            return await self._get_recent_opportunities_fallback(limit)
    
    async def _get_trending_by_interactions(
        self,
        threshold_date: datetime,
        limit: int,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """
        Get trending opportunities based on interaction counts.
        
        Args:
            threshold_date: Only count interactions after this date
            limit: Maximum number of opportunities
            
        Returns:
            List of OpportunitySchema sorted by interaction count
        """
        try:
            # Get interaction counts per opportunity
            interaction_counts = await self.interaction_repository.get_opportunity_interaction_counts(
                threshold_date=threshold_date,
                limit=limit,
                session=session
            )
            
            if not interaction_counts:
                # No interactions found, fall back to recent opportunities
                logger.debug("No interactions found, using recent opportunities fallback")
                return await self._get_recent_opportunities_fallback(limit, session=session)
            
            # Extract opportunity IDs
            opportunity_ids = [str(opp_id) for opp_id, _ in interaction_counts]
            
            # Fetch full opportunity details
            # Convert string IDs to int for get_by_ids
            opportunity_ids_int = [int(opp_id) for opp_id in opportunity_ids]
            opportunities = await self.opportunity_repository.get_by_ids(opportunity_ids_int, session=session)
            
            # Convert to schemas using from_orm_entity for proper ORM -> Schema conversion
            opportunity_schemas = []
            for opp in opportunities:
                try:
                    schema = OpportunitySchema.from_orm_entity(opp)
                    opportunity_schemas.append(schema)
                except Exception as e:
                    logger.warning(f"Error converting opportunity {opp.id} to schema: {e}")
                    continue
            
            return opportunity_schemas[:limit]
            
        except Exception as e:
            logger.error(f"Error getting trending by interactions: {e}", exc_info=True)
            return await self._get_recent_opportunities_fallback(limit)
    
    async def _get_recent_opportunities_fallback(self, limit: int, session: AsyncSession | None = None) -> List[OpportunitySchema]:
        """
        Fallback: Get recent opportunities when trending data is unavailable.
        
        Args:
            limit: Maximum number of opportunities
            
        Returns:
            List of recent opportunities
        """
        logger.debug(f"Using fallback: fetching {limit} recent opportunities")
        
        try:
            # Use get_paged_items_with_deadline with no deadline filter to get recent active opportunities
            from shared.models.core.pageable import PageRequestSchema
            pageable = PageRequestSchema(
                page=1,
                size=limit,
                sort='created_at',
                direction='DESC'
            )
            
            opportunities, _ = await self.opportunity_repository.get_paged_items_with_filters(
                pageable,
                deadline_keyword=None,
                expired=False,
                session=session
            )
            
            # Convert to schemas using from_orm_entity
            opportunity_schemas = []
            for opp in opportunities:
                try:
                    schema = OpportunitySchema.from_orm_entity(opp)
                    opportunity_schemas.append(schema)
                except Exception as e:
                    logger.warning(f"Error converting opportunity {opp.id} to schema: {e}")
                    continue
            
            return opportunity_schemas
            
        except Exception as e:
            logger.error(f"Error in fallback recent opportunities: {e}", exc_info=True)
            return []

