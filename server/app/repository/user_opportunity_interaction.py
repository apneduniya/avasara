"""
Repository for user-opportunity interactions.
"""

from typing import Optional, List, Dict
from datetime import datetime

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
    
    async def get_user_likes(
        self,
        user_id: str
    ) -> list[UserOpportunityInteractionOrm]:
        """
        Get all like interactions for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of like interactions
        """
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.interaction_type == 'like'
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
    
    async def save_feedback(
        self,
        user_id: str,
        opportunity_id: str,
        rating: Optional[int] = None,
        reason: Optional[str] = None
    ) -> UserOpportunityInteractionOrm:
        """
        Save feedback for an opportunity.
        
        Args:
            user_id: User ID
            opportunity_id: Opportunity ID
            rating: Rating (1-5) or None
            reason: Feedback reason (e.g., 'helpful', 'not_relevant', 'saved')
            
        Returns:
            Saved interaction ORM with feedback
        """
        from datetime import datetime, timezone
        
        async with get_db_session() as session:
            # Check if interaction already exists
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update existing interaction with feedback
                existing.feedback_rating = rating
                existing.feedback_reason = reason
                existing.feedback_timestamp = datetime.now(timezone.utc)
                # If rating is high (4-5), mark as like; if low (1-2), mark as dislike
                if rating is not None:
                    if rating >= 4:
                        existing.interaction_type = "like"
                    elif rating <= 2:
                        existing.interaction_type = "dislike"
                await session.flush()
                await session.refresh(existing)
                logger.debug(f"Updated feedback: user={user_id}, opportunity={opportunity_id}, rating={rating}, reason={reason}")
                return existing
            else:
                # Create new interaction with feedback
                interaction_type = "like" if rating and rating >= 4 else ("dislike" if rating and rating <= 2 else "like")
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type=interaction_type,
                    feedback_rating=rating,
                    feedback_reason=reason,
                    feedback_timestamp=datetime.now(timezone.utc)
                )
                session.add(interaction)
                await session.flush()
                await session.refresh(interaction)
                logger.debug(f"Created feedback: user={user_id}, opportunity={opportunity_id}, rating={rating}, reason={reason}")
                return interaction
    
    async def get_opportunity_interaction_counts(
        self,
        threshold_date: Optional[datetime] = None,
        limit: int = 10
    ) -> List[tuple[int, int]]:
        """
        Get opportunity interaction counts for trending calculation.
        
        Args:
            threshold_date: Only count interactions after this date (optional)
            limit: Maximum number of opportunities to return
            
        Returns:
            List of tuples (opportunity_id, interaction_count) sorted by count descending
        """
        from sqlalchemy import func
        from datetime import datetime, timezone
        
        async with get_db_session() as session:
            try:
                stmt = (
                    select(
                        UserOpportunityInteractionOrm.opportunity_id,
                        func.count(UserOpportunityInteractionOrm.id).label('count')
                    )
                    .group_by(UserOpportunityInteractionOrm.opportunity_id)
                )
                
                if threshold_date:
                    stmt = stmt.where(UserOpportunityInteractionOrm.created_at >= threshold_date)
                
                stmt = stmt.order_by(func.count(UserOpportunityInteractionOrm.id).desc())
                stmt = stmt.limit(limit)
                
                result = await session.execute(stmt)
                rows = result.all()
                
                # Convert to list of tuples (opportunity_id as int, count)
                return [(int(opp_id), count) for opp_id, count in rows]
                
            except Exception as e:
                logger.error(f"Error getting opportunity interaction counts: {e}", exc_info=True)
                return []

