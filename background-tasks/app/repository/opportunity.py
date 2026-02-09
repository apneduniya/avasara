"""
Opportunity Repository for background tasks.
"""

from typing import Literal
import logging
from sqlalchemy import update, func
from shared.models.opportunity import OpportunityOrm
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class OpportunityRepository:
    """Repository for opportunity database operations in background tasks."""

    async def increment_interaction_counts(
        self,
        opportunity_id: int,
        field: Literal["like_count", "view_count", "dislike_count", "click_count", "bookmark_count"],
        amount: int = 1
    ) -> bool:
        """
        Atomically increment interaction counts for an opportunity.

        Args:
            opportunity_id: ID of the opportunity
            field: Field to increment (like_count, view_count, dislike_count, click_count, bookmark_count)
            amount: Amount to increment by (can be negative for decrement)

        Returns:
            True if successful
        """
        async with get_db_session() as session:
            try:
                # Update both the specific field and the total interaction_count
                # Use func.greatest to ensure counts never drop below zero
                stmt = (
                    update(OpportunityOrm)
                    .where(OpportunityOrm.id == opportunity_id)
                    .values(
                        {
                            field: func.greatest(0, getattr(OpportunityOrm, field) + amount),
                            "interaction_count": func.greatest(0, OpportunityOrm.interaction_count + amount)
                        }
                    )
                )
                await session.execute(stmt)
                await session.commit()
                logger.debug(f"Incremented {field} for opportunity {opportunity_id} by {amount}")
                return True
            except Exception as e:
                logger.error(f"Error incrementing {field} for opportunity {opportunity_id}: {e}")
                await session.rollback()
                return False

    async def archive_opportunity(self, opportunity_id: int) -> bool:
        """
        Mark an opportunity as archived.

        Args:
            opportunity_id: ID of the opportunity

        Returns:
            True if successful
        """
        async with get_db_session() as session:
            try:
                stmt = (
                    update(OpportunityOrm)
                    .where(OpportunityOrm.id == opportunity_id)
                    .values(is_archived=True)
                )
                await session.execute(stmt)
                await session.commit()
                logger.info(f"Archived opportunity {opportunity_id}")
                return True
            except Exception as e:
                logger.error(f"Error archiving opportunity {opportunity_id}: {e}")
                await session.rollback()
                return False
