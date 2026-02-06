"""
Ranking Repository for background tasks.
"""

import logging
from sqlalchemy import delete
from shared.models.user_opportunity_ranking import UserOpportunityRanking
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class RankingRepository:
    """Repository for user opportunity ranking operations in background tasks."""

    async def remove_user_ranking(self, user_id: str, opportunity_id: int) -> bool:
        """
        Remove a specific opportunity from a user's rankings.

        Args:
            user_id: ID of the user
            opportunity_id: ID of the opportunity

        Returns:
            True if successful
        """
        async with get_db_session() as session:
            try:
                stmt = (
                    delete(UserOpportunityRanking)
                    .where(
                        UserOpportunityRanking.user_id == user_id,
                        UserOpportunityRanking.opportunity_id == opportunity_id
                    )
                )
                await session.execute(stmt)
                await session.commit()
                logger.debug(f"Removed ranking for user {user_id}, opportunity {opportunity_id}")
                return True
            except Exception as e:
                logger.error(f"Error removing ranking for user {user_id}: {e}")
                await session.rollback()
                return False
