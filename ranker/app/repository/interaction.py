"""
Interaction Repository for the ranker.
"""

import logging
from typing import List, Set
from sqlalchemy import select
from shared.models.user_opportunity_interaction import UserOpportunityInteractionOrm
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class InteractionRepository:
    """Repository for user interaction database operations in the ranker."""

    async def get_disliked_opportunity_ids(self, user_id: str) -> Set[int]:
        """
        Get all opportunity IDs that a user has disliked.

        Args:
            user_id: ID of the user

        Returns:
            Set of disliked opportunity IDs
        """
        async with get_db_session() as session:
            try:
                stmt = select(UserOpportunityInteractionOrm.opportunity_id).where(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.interaction_type == "dislike"
                )
                result = await session.execute(stmt)
                return {int(row[0]) for row in result.all()}
            except Exception as e:
                logger.error(f"Error getting disliked opportunities for user {user_id}: {e}")
                return set()
