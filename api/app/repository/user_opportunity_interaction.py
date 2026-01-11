"""
Repository for user-opportunity interactions.
"""

from typing import Optional, List, Dict, cast
from datetime import datetime, timezone

from sqlalchemy import select, and_

from shared.models.user_opportunity_interaction import UserOpportunityInteractionOrm
from repository.base import GenericRepository
from infra.postgres.session import get_db_session
from core.logging import logger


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
        
        Optimized: Uses single transaction with SELECT FOR UPDATE for atomic operation.
        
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
            # Use SELECT FOR UPDATE to lock the row if it exists
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            ).with_for_update()
            
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update existing interaction (fast path - no refresh needed)
                setattr(existing, 'interaction_type', interaction_type)
                setattr(existing, 'dislike_reason', dislike_reason)
                setattr(existing, 'dislike_feedback_text', dislike_feedback_text)
                await session.flush()
                logger.debug(f"Updated interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}")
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
                logger.debug(f"Created interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}")
                return interaction
    
    async def toggle_interaction(
        self,
        user_id: str,
        opportunity_id: str,
        interaction_type: str
    ) -> Optional[UserOpportunityInteractionOrm]:
        """
        Toggle interaction: if it exists with the same type, delete it; otherwise create/update it.
        
        Optimized: Single transaction with one query using SELECT FOR UPDATE.
        
        Args:
            user_id: User ID
            opportunity_id: Opportunity ID
            interaction_type: 'like' or 'dislike' to toggle
            
        Returns:
            Interaction ORM if created/updated, None if deleted
        """
        async with get_db_session() as session:
            # Single query to get existing interaction (if any) with lock for atomicity
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            ).with_for_update()
            
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            existing_type = cast(str | None, existing.interaction_type) if existing else None
            if existing and existing_type == interaction_type:
                # Same type exists - delete it (toggle off)
                await session.delete(existing)
                await session.flush()
                logger.debug(f"Deleted interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}")
                return None
            elif existing:
                # Different type exists - update to new type
                setattr(existing, 'interaction_type', interaction_type)
                setattr(existing, 'dislike_reason', None)
                setattr(existing, 'dislike_feedback_text', None)
                
                await session.flush()
                logger.debug(f"Updated interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}")
                return existing
            else:
                # No interaction exists - create new one
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type=interaction_type,
                    dislike_reason=None,
                    dislike_feedback_text=None
                )
                session.add(interaction)
                await session.flush()
                logger.debug(f"Created interaction: user={user_id}, opportunity={opportunity_id}, type={interaction_type}")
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
    
    async def get_user_viewed_opportunities(
        self,
        user_id: str,
        opportunity_ids: Optional[List[str]] = None
    ) -> set[str]:
        """
        Get set of opportunity IDs that the user has viewed.
        
        Args:
            user_id: User ID
            opportunity_ids: Optional list to filter by specific opportunities
            
        Returns:
            Set of opportunity IDs that user has viewed
        """
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm.opportunity_id).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.interaction_type == 'view'
                )
            )
            
            if opportunity_ids:
                stmt = stmt.where(UserOpportunityInteractionOrm.opportunity_id.in_(opportunity_ids))
            
            result = await session.execute(stmt)
            viewed_ids = result.scalars().all()
            return set(viewed_ids)
    
    async def track_view(
        self,
        user_id: str,
        opportunity_id: str
    ) -> UserOpportunityInteractionOrm:
        """
        Track that a user viewed an opportunity.
        Creates a 'view' interaction if it doesn't exist, otherwise updates timestamp.
        
        Args:
            user_id: User ID
            opportunity_id: Opportunity ID
            
        Returns:
            Saved interaction ORM
        """
        from datetime import datetime, timezone
        
        async with get_db_session() as session:
            # Check if view interaction already exists
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id,
                    UserOpportunityInteractionOrm.interaction_type == 'view'
                )
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update timestamp
                setattr(existing, 'created_at', datetime.now(timezone.utc))
                await session.flush()
                await session.refresh(existing)
                logger.debug(f"Updated view timestamp: user={user_id}, opportunity={opportunity_id}")
                return existing
            else:
                # Create new view interaction
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type='view'
                )
                session.add(interaction)
                await session.flush()
                await session.refresh(interaction)
                logger.debug(f"Tracked view: user={user_id}, opportunity={opportunity_id}")
                return interaction
    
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
            return {cast(str, interaction.opportunity_id): interaction for interaction in interactions}
    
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
                setattr(existing, 'feedback_rating', rating)
                setattr(existing, 'feedback_reason', reason)
                setattr(existing, 'feedback_timestamp', datetime.now(timezone.utc))
                # If rating is high (4-5), mark as like; if low (1-2), mark as dislike
                if rating is not None:
                    if rating >= 4:
                        setattr(existing, 'interaction_type', "like")
                    elif rating <= 2:
                        setattr(existing, 'interaction_type', "dislike")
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

