"""
Main trending service for opportunities.
"""

import logging
from datetime import timedelta
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.opportunity import OpportunitySchema
from app.service.trending.calculator import TrendingCalculator
from app.service.trending.diversity import DiversityFilter
from app.repository.opportunity import OpportunityRepository
from infra.config import config
from shared.constants.timestamp import utc_now

logger = logging.getLogger(__name__)


class TrendingService:
    """Service for managing trending opportunities."""
    
    def __init__(self):
        self.calculator = TrendingCalculator()
        self.diversity_filter = DiversityFilter()
        self.opportunity_repo = OpportunityRepository()
    
    async def get_trending_opportunities(
        self,
        limit: int = config.RANKING_RECENT_OPPORTUNITIES_LIMIT,
        time_window_hours: int = 168,  # 1 week
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """
        Get trending opportunities using multi-signal algorithm.
        
        Args:
            limit: Maximum number of opportunities to return
            time_window_hours: Time window for trending calculation
            session: Optional database session
            
        Returns:
            List of trending opportunities with diversity applied
        """
        try:
            # Update trending scores for recent opportunities
            await self._update_trending_scores(time_window_hours, session)
            
            # Query opportunities by trending score
            opportunities = await self._get_opportunities_by_trending_score(limit * 2, session)
            
            # Apply diversity filtering
            diverse_opportunities = self.diversity_filter.apply_diversity_filter(
                opportunities, limit
            )
            
            logger.info(f"Retrieved {len(diverse_opportunities)} trending opportunities")
            return diverse_opportunities
            
        except Exception as e:
            logger.error(f"Error getting trending opportunities: {e}")
            return await self._get_fallback_opportunities(limit, session)
    
    async def update_opportunity_trending_score(
        self,
        opportunity_id: int,
        session: AsyncSession | None = None
    ) -> bool:
        """
        Update trending score for a specific opportunity.
        
        Args:
            opportunity_id: ID of opportunity to update
            session: Optional database session
            
        Returns:
            True if update was successful
        """
        try:
            opportunity = await self.opportunity_repo.get_by_id(opportunity_id, session=session)
            if not opportunity:
                logger.warning(f"Opportunity {opportunity_id} not found")
                return False
            
            trending_score = self.calculator.calculate_trending_score(opportunity)
            
            await self.opportunity_repo.update_trending_score(
                opportunity_id, trending_score, session=session
            )
            
            logger.debug(f"Updated trending score for opportunity {opportunity_id}: {trending_score}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating trending score for opportunity {opportunity_id}: {e}")
            return False
    
    async def _update_trending_scores(
        self,
        time_window_hours: int,
        session: AsyncSession | None = None
    ) -> None:
        """Update trending scores for opportunities in time window."""
        try:
            cutoff_time = utc_now() - timedelta(hours=time_window_hours)
            
            opportunities = await self.opportunity_repo.get_opportunities_for_trending_update(
                cutoff_time, session=session
            )
            
            updated_count = 0
            for opp in opportunities:
                try:
                    trending_score = self.calculator.calculate_trending_score(opp)
                    
                    await self.opportunity_repo.update_trending_score(
                        opp.id, trending_score, session=session
                    )
                    updated_count += 1
                    
                except Exception as e:
                    logger.warning(f"Error updating trending score for opportunity {opp.id}: {e}")
                    continue
            
            logger.info(f"Updated trending scores for {updated_count} opportunities")
            
        except Exception as e:
            logger.error(f"Error updating trending scores: {e}")
    
    async def _get_opportunities_by_trending_score(
        self,
        limit: int,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """Get opportunities sorted by trending score."""
        try:
            from shared.models.core.pageable import PageRequestSchema
            
            pageable = PageRequestSchema(
                page=1,
                size=limit,
                sort="trending_score",
                direction="DESC"
            )
            
            opportunities, _ = await self.opportunity_repo.get_opportunities(
                pageable, expired=False, session=session
            )
            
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
            logger.error(f"Error getting opportunities by trending score: {e}")
            return []
    
    async def _get_fallback_opportunities(
        self,
        limit: int,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """Fallback to recency-based opportunities if trending fails."""
        try:
            from shared.models.core.pageable import PageRequestSchema
            
            pageable = PageRequestSchema(
                page=1, 
                size=limit, 
                sort="created_at", 
                direction="DESC"
            )
            
            opportunities, _ = await self.opportunity_repo.get_opportunities(
                pageable, expired=False, session=session
            )
            
            opportunity_schemas = []
            for opp in opportunities:
                try:
                    schema = OpportunitySchema.from_orm_entity(opp)
                    opportunity_schemas.append(schema)
                except Exception as e:
                    logger.warning(f"Error converting opportunity {opp.id} to schema: {e}")
                    continue
            
            logger.info(f"Using fallback: returned {len(opportunity_schemas)} recent opportunities")
            return opportunity_schemas
            
        except Exception as e:
            logger.error(f"Error in fallback opportunities: {e}")
            return []
    
    async def update_recent_opportunities(self, hours: int = 24) -> int:
        """
        Update trending scores for opportunities from last N hours.
        
        Args:
            hours: How many hours back to consider recent
            
        Returns:
            Number of opportunities updated
        """
        try:
            from datetime import timedelta
            
            cutoff_time = utc_now() - timedelta(hours=hours)
            opportunities = await self.opportunity_repo.get_opportunities_for_trending_update(
                cutoff_time, session=None
            )
            
            updated_count = 0
            batch_size = getattr(config, 'TRENDING_BATCH_SIZE', 100)
            
            # Process in batches
            for i in range(0, len(opportunities), batch_size):
                batch = opportunities[i:i + batch_size]
                batch_updated = await self._update_opportunities_batch(batch)
                updated_count += batch_updated
                
                logger.debug(f"Processed batch {i//batch_size + 1}: {batch_updated} opportunities updated")
            
            logger.info(f"Updated trending scores for {updated_count} recent opportunities")
            return updated_count
            
        except Exception as e:
            logger.error(f"Error updating recent opportunities: {e}")
            return 0
    
    async def update_all_opportunities(self) -> int:
        """
        Full recalculation of all active opportunities.
        
        Returns:
            Number of opportunities updated
        """
        try:
            from shared.models.core.pageable import PageRequestSchema
            
            # Get all active opportunities in batches
            batch_size = getattr(config, 'TRENDING_BATCH_SIZE', 100)
            page = 1
            updated_count = 0
            
            while True:
                pageable = PageRequestSchema(
                    page=page,
                    size=batch_size,
                    sort="created_at",
                    direction="DESC"
                )
                
                opportunities, total_count = await self.opportunity_repo.get_opportunities(
                    pageable, expired=False, session=None
                )
                
                if not opportunities:
                    break
                
                batch_updated = await self._update_opportunities_batch(opportunities)
                updated_count += batch_updated
                
                logger.debug(f"Processed page {page}: {batch_updated} opportunities updated")
                
                # Check if we've processed all opportunities
                if len(opportunities) < batch_size:
                    break
                    
                page += 1
            
            logger.info(f"Full recalculation completed for {updated_count} opportunities")
            return updated_count
            
        except Exception as e:
            logger.error(f"Error in full trending recalculation: {e}")
            return 0
    
    async def _update_opportunities_batch(self, opportunities: List) -> int:
        """
        Update trending scores for a batch of opportunities.
        
        Args:
            opportunities: List of opportunity ORM entities
            
        Returns:
            Number of opportunities successfully updated
        """
        updated_count = 0
        
        for opp in opportunities:
            try:
                trending_score = self.calculator.calculate_trending_score(opp)
                
                success = await self.opportunity_repo.update_trending_score(
                    opp.id, trending_score, session=None
                )
                
                if success:
                    updated_count += 1
                    
            except Exception as e:
                logger.warning(f"Error updating trending score for opportunity {opp.id}: {e}")
                continue
        
        return updated_count
