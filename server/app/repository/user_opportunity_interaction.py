"""
Repository for user-opportunity interactions.
"""

from typing import Optional, List, Dict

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
        interaction_type: str,
        dislike_reason: Optional[str] = None,
        dislike_feedback_text: Optional[str] = None
    ) -> UserOpportunityInteractionOrm:
        """
        Save or update interaction between user and opportunity.
        
        Args:
            user_id: User ID
            opportunity_id: Opportunity ID
            interaction_type: 'like' or 'dislike'
            dislike_reason: Optional predefined reason code for dislikes
            dislike_feedback_text: Optional user text feedback for dislikes
            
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
                existing.dislike_reason = dislike_reason
                existing.dislike_feedback_text = dislike_feedback_text
                await session.flush()
                await session.refresh(existing)
                logger.debug(f"Updated interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}, reason={dislike_reason}")
                return existing
            else:
                # Create new interaction
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type=interaction_type,
                    dislike_reason=dislike_reason,
                    dislike_feedback_text=dislike_feedback_text
                )
                session.add(interaction)
                await session.flush()
                await session.refresh(interaction)
                logger.debug(f"Created interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}, reason={dislike_reason}")
                return interaction
    
    async def get_user_dislikes(
        self,
        user_id: str
    ) -> list[UserOpportunityInteractionOrm]:
        """
        Get all dislike interactions for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of dislike interactions with reasons
        """
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.interaction_type == 'dislike'
                )
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())
    
    async def get_user_interactions_for_opportunities(
        self,
        user_id: str,
        opportunity_ids: List[str]
    ) -> Dict[str, UserOpportunityInteractionOrm]:
        """
        Get user interactions for multiple opportunities.
        
        Args:
            user_id: User ID
            opportunity_ids: List of opportunity IDs
            
        Returns:
            Dict mapping opportunity_id to interaction ORM
        """
        if not opportunity_ids:
            return {}
        
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id.in_(opportunity_ids)
                )
            )
            result = await session.execute(stmt)
            interactions = result.scalars().all()
            
            # Return as dict keyed by opportunity_id
            return {interaction.opportunity_id: interaction for interaction in interactions}

