"""
Repository for user-opportunity interactions.
"""

from typing import Optional

from sqlalchemy import select, and_

from app.models.repository.user_opportunity_interaction import UserOpportunityInteractionOrm
from app.repository.core.repository import GenericRepository
from app.repository.core.session import get_db_session
from app.core.logging import logger


class UserOpportunityInteractionRepository(GenericRepository[UserOpportunityInteractionOrm]):
    """Repository for user-opportunity interactions."""
    
    def __init__(self):
        super().__init__(UserOpportunityInteractionOrm)
        logger.debug("Initialized UserOpportunityInteractionRepository")
    
    async def get_interaction(
        self,
        user_id: str,
        opportunity_id: str
    ) -> Optional[UserOpportunityInteractionOrm]:
        """
        Get interaction between user and opportunity.
        
        Args:
            user_id: User ID
            opportunity_id: Opportunity ID
            
        Returns:
            Interaction ORM or None if not found
        """
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
    
    async def save_or_update_interaction(
        self,
        user_id: str,
        opportunity_id: str,
        interaction_type: str
    ) -> UserOpportunityInteractionOrm:
        """
        Save or update interaction between user and opportunity.
        
        Args:
            user_id: User ID
            opportunity_id: Opportunity ID
            interaction_type: 'like' or 'dislike'
            
        Returns:
            Saved interaction ORM
        """
        async with get_db_session() as session:
            # Check if interaction already exists (in same session)
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update existing interaction
                existing.interaction_type = interaction_type
                await session.flush()
                await session.refresh(existing)
                logger.debug(f"Updated interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}")
                return existing
            else:
                # Create new interaction
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type=interaction_type
                )
                session.add(interaction)
                await session.flush()
                await session.refresh(interaction)
                logger.debug(f"Created interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}")
                return interaction

