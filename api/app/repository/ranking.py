"""
Repository for user ranking data access.
"""

from datetime import datetime
from typing import List, Optional
from contextlib import AsyncExitStack
from sqlalchemy import select, delete, desc
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.user_rank_snapshot import UserRankSnapshot
from shared.models.user_opportunity_ranking import UserOpportunityRanking
from app.repository.base import GenericRepository
from infra.postgres.session import get_db_session
from infra.config import config


class RankingRepository(GenericRepository[UserRankSnapshot]):
    """Repository for ranking-related database operations."""
    
    def __init__(self):
        super().__init__(UserRankSnapshot)
    
    async def get_user_ranking_snapshot(
        self, 
        user_id: str, 
        session: AsyncSession | None = None
    ) -> Optional[UserRankSnapshot]:
        """Get ranking snapshot for a user."""
        async with AsyncExitStack() as stack:
            if session is None:
                session = await stack.enter_async_context(get_db_session())
            
            result = await session.execute(
                select(UserRankSnapshot).where(UserRankSnapshot.user_id == user_id)
            )
            return result.scalar_one_or_none()
    
    async def get_user_ranked_opportunities(
        self, 
        user_id: str, 
        limit: int = config.RANKING_RECENT_OPPORTUNITIES_LIMIT,
        session: AsyncSession | None = None
    ) -> List[UserOpportunityRanking]:
        """Get ranked opportunities for a user, ordered by rank position."""
        async with AsyncExitStack() as stack:
            if session is None:
                session = await stack.enter_async_context(get_db_session())
            
            result = await session.execute(
                select(UserOpportunityRanking)
                .where(UserOpportunityRanking.user_id == user_id)
                .order_by(UserOpportunityRanking.rank_position)
                .limit(limit)
            )
            return list(result.scalars().all())

