"""
User Opportunity Interaction Repository.

Handles persistence of user feedback (likes, dislikes, views).
"""

import logging
from typing import Optional, List, cast

from sqlalchemy import select, and_, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert

from shared.models.user_opportunity_interaction import UserOpportunityInteractionOrm
from infra.postgres import get_db_session
from shared.constants.timestamp import utc_now

logger = logging.getLogger(__name__)


class UserOpportunityInteractionRepository:
    """
    Repository for user-opportunity interactions.
    
    Handles atomic upserts and queries for:
    - Likes (positive feedback)
    - Dislikes (negative feedback with reasons)
    - Views (implicit interest)
    """
    
    async def save_or_update_interaction(
        self,
        user_id: str,
        opportunity_id: str,
        interaction_type: str,
        dislike_reason: Optional[str] = None,
        dislike_feedback_text: Optional[str] = None
    ) -> UserOpportunityInteractionOrm:
        """
        Save or update a user interaction.
        
        Uses PostgreSQL upsert for atomic operation.
        
        Args:
            user_id: User identifier
            opportunity_id: Opportunity identifier
            interaction_type: 'like', 'dislike', or 'view'
            dislike_reason: Predefined reason code (for dislikes)
            dislike_feedback_text: Free text feedback (for dislikes)
            
        Returns:
            The created/updated interaction record
        """
        async with get_db_session() as session:
            now = utc_now()
            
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
                # Update existing interaction
                setattr(existing, 'interaction_type', cast(str, interaction_type))
                setattr(existing, 'dislike_reason', cast(str, dislike_reason))
                setattr(existing, 'dislike_feedback_text', cast(str, dislike_feedback_text))
                existing.updated_at = now
                await session.commit()
                await session.refresh(existing)
                logger.debug(f"Updated interaction: {user_id} -> {opportunity_id}")
                return existing
            else:
                # Create new interaction
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type=interaction_type,
                    dislike_reason=dislike_reason,
                    dislike_feedback_text=dislike_feedback_text,
                    created_at=now
                )
                session.add(interaction)
                await session.commit()
                await session.refresh(interaction)
                logger.debug(f"Created interaction: {user_id} -> {opportunity_id}")
                return interaction
    
    async def track_view(
        self,
        user_id: str,
        opportunity_id: str
    ) -> None:
        """
        Track an opportunity view.

        Only creates if no existing interaction (view is weakest signal).
        Does not overwrite likes/dislikes.

        Args:
            user_id: User identifier
            opportunity_id: Opportunity identifier
        """
        async with get_db_session() as session:
            # Check if any interaction exists
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()

            if existing:
                # Don't overwrite stronger signals
                logger.debug(f"View skipped (existing interaction): {user_id} -> {opportunity_id}")
                return

            # Create view interaction
            now = utc_now()
            interaction = UserOpportunityInteractionOrm(
                user_id=user_id,
                opportunity_id=opportunity_id,
                interaction_type="view",
                created_at=now
            )
            session.add(interaction)
            await session.commit()
            logger.debug(f"Tracked view: {user_id} -> {opportunity_id}")

    async def track_click(
        self,
        user_id: str,
        opportunity_id: str
    ) -> None:
        """
        Track an opportunity click.

        Only creates if no existing interaction (click is engagement signal).
        Does not overwrite likes/dislikes.

        Args:
            user_id: User identifier
            opportunity_id: Opportunity identifier
        """
        async with get_db_session() as session:
            # Check if any interaction exists
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()

            if existing:
                # Don't overwrite stronger signals
                logger.debug(f"Click skipped (existing interaction): {user_id} -> {opportunity_id}")
                return

            # Create click interaction
            now = utc_now()
            interaction = UserOpportunityInteractionOrm(
                user_id=user_id,
                opportunity_id=opportunity_id,
                interaction_type="click",
                created_at=now
            )
            session.add(interaction)
            await session.commit()
            logger.debug(f"Tracked click: {user_id} -> {opportunity_id}")
    
    async def toggle_interaction(
        self,
        user_id: str,
        opportunity_id: str,
        interaction_type: str
    ) -> Optional[UserOpportunityInteractionOrm]:
        """
        Toggle an interaction (for like button behavior).
        
        If same type exists -> delete (unlike)
        If different type exists -> update
        If nothing exists -> create
        
        Args:
            user_id: User identifier
            opportunity_id: Opportunity identifier
            interaction_type: 'like' or 'dislike'
            
        Returns:
            The interaction if created/updated, None if deleted
        """
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing and cast(str, existing.interaction_type) == interaction_type:
                # Same type -> toggle off (delete)
                await session.delete(existing)
                await session.commit()
                logger.debug(f"Toggled off: {user_id} -> {opportunity_id}")
                return None
            elif existing:
                # Different type -> update
                setattr(existing, 'interaction_type', cast(str, interaction_type))
                setattr(existing, 'dislike_reason', None)
                setattr(existing, 'dislike_feedback_text', None)
                setattr(existing, 'updated_at', utc_now())
                await session.commit()
                await session.refresh(existing)
                logger.debug(f"Toggled type: {user_id} -> {opportunity_id}")
                return existing
            else:
                # Nothing exists -> create
                now = utc_now()
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type=interaction_type,
                    created_at=now
                )
                session.add(interaction)
                await session.commit()
                await session.refresh(interaction)
                logger.debug(f"Created toggle: {user_id} -> {opportunity_id}")
                return interaction
    
    async def get_user_likes(self, user_id: str) -> List[str]:
        """Get all opportunity IDs that user has liked."""
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm.opportunity_id).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.interaction_type == "like"
                )
            )
            result = await session.execute(stmt)
            return [row[0] for row in result.fetchall()]
    
    async def get_user_dislikes(self, user_id: str) -> List[UserOpportunityInteractionOrm]:
        """Get all dislike interactions for a user (includes reasons)."""
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.interaction_type == "dislike"
                )
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())
    
    async def get_user_views(self, user_id: str) -> List[str]:
        """Get all opportunity IDs that user has viewed."""
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm.opportunity_id).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.interaction_type == "view"
                )
            )
            result = await session.execute(stmt)
            return [row[0] for row in result.fetchall()]

    async def get_interaction(
        self,
        user_id: str,
        opportunity_id: str
    ) -> Optional[UserOpportunityInteractionOrm]:
        """Get interaction between user and opportunity."""
        async with get_db_session() as session:
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

