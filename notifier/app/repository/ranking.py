"""
Repository for user ranking data access in notifier.
"""

from typing import List
from contextlib import AsyncExitStack
from sqlalchemy import select

from shared.models.user_opportunity_ranking import UserOpportunityRanking
from infra.postgres import get_db_session

class RankingRepository:
    """Repository for ranking-related database operations."""
    
    async def get_user_ranked_opportunities(
        self, 
        user_id: str, 
        limit: int = 3
    ) -> List[UserOpportunityRanking]:
        """Get ranked opportunities for a user, ordered by rank position."""
        async with AsyncExitStack() as stack:
            session = await stack.enter_async_context(get_db_session())
            
            result = await session.execute(
                select(UserOpportunityRanking)
                .where(UserOpportunityRanking.user_id == user_id)
                .order_by(UserOpportunityRanking.rank_position)
                .limit(limit)
            )
            return list(result.scalars().all())
