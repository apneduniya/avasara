"""
Repository for user-opportunity interactions.
"""

from typing import List, Dict, cast
from contextlib import AsyncExitStack

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.user_opportunity_interaction import UserOpportunityInteractionOrm
from app.repository.base import GenericRepository
from infra.postgres.session import get_db_session
from app.core.logging import logger
from shared.constants.timestamp import utc_now, UTCDateTime


class UserOpportunityInteractionRepository(GenericRepository[UserOpportunityInteractionOrm]):
    """Repository for user-opportunity interactions."""
    
    def __init__(self):
        super().__init__(UserOpportunityInteractionOrm)
        logger.debug("Initialized UserOpportunityInteractionRepository")
    
    async def get_interaction(
        self,
        user_id: str,
        opportunity_id: str,
        session: AsyncSession | None = None
    ) -> UserOpportunityInteractionOrm | None:
        """Get interaction between user and opportunity."""
        stmt = select(UserOpportunityInteractionOrm).where(
            and_(
                UserOpportunityInteractionOrm.user_id == user_id,
                UserOpportunityInteractionOrm.opportunity_id == opportunity_id
            )
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()
    
    async def save_or_update_interaction(
        self,
        user_id: str,
        opportunity_id: str,
        interaction_type: str,
        dislike_reason: str | None = None,
        dislike_feedback_text: str | None = None,
        session: AsyncSession | None = None
    ) -> UserOpportunityInteractionOrm:
        """Save or update interaction between user and opportunity."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return await self._save_or_update_interaction_internal(
                s, user_id, opportunity_id, interaction_type, 
                dislike_reason, dislike_feedback_text
            )

    async def _save_or_update_interaction_internal(
        self,
        session: AsyncSession,
        user_id: str,
        opportunity_id: str,
        interaction_type: str,
        dislike_reason: str | None = None,
        dislike_feedback_text: str | None = None
    ) -> UserOpportunityInteractionOrm:
        stmt = select(UserOpportunityInteractionOrm).where(
            and_(
                UserOpportunityInteractionOrm.user_id == user_id,
                UserOpportunityInteractionOrm.opportunity_id == opportunity_id
            )
        ).with_for_update()
        
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            setattr(existing, 'interaction_type', interaction_type)
            setattr(existing, 'dislike_reason', dislike_reason)
            setattr(existing, 'dislike_feedback_text', dislike_feedback_text)
            await session.flush()
            return existing
        else:
            interaction = UserOpportunityInteractionOrm(
                user_id=user_id,
                opportunity_id=opportunity_id,
                interaction_type=interaction_type,
                dislike_reason=dislike_reason,
                dislike_feedback_text=dislike_feedback_text
            )
            session.add(interaction)
            await session.flush()
            return interaction
    
    async def toggle_interaction(
        self,
        user_id: str,
        opportunity_id: str,
        interaction_type: str,
        dislike_reason: str | None = None,
        dislike_feedback_text: str | None = None,
        session: AsyncSession | None = None
    ) -> tuple[UserOpportunityInteractionOrm | None, str | None]:
        """
        Toggle interaction: if it exists with same type delete; else create/update.
        Returns (new_interaction, previous_interaction_type).
        """
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return await self._toggle_interaction_internal(
                s, user_id, opportunity_id, interaction_type,
                dislike_reason, dislike_feedback_text
            )

    async def _toggle_interaction_internal(
        self,
        session: AsyncSession,
        user_id: str,
        opportunity_id: str,
        interaction_type: str,
        dislike_reason: str | None = None,
        dislike_feedback_text: str | None = None
    ) -> tuple[UserOpportunityInteractionOrm | None, str | None]:
        stmt = select(UserOpportunityInteractionOrm).where(
            and_(
                UserOpportunityInteractionOrm.user_id == user_id,
                UserOpportunityInteractionOrm.opportunity_id == opportunity_id
            )
        ).with_for_update()
        
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()
        previous_type = cast(str | None, existing.interaction_type) if existing else None
        
        if existing and cast(str | None, existing.interaction_type) == interaction_type:
            await session.delete(existing)
            await session.flush()
            return None, previous_type
        elif existing:
            setattr(existing, 'interaction_type', interaction_type)
            setattr(existing, 'dislike_reason', dislike_reason)
            setattr(existing, 'dislike_feedback_text', dislike_feedback_text)
            await session.flush()
            return existing, previous_type
        else:
            interaction = UserOpportunityInteractionOrm(
                user_id=user_id,
                opportunity_id=opportunity_id,
                interaction_type=interaction_type,
                dislike_reason=dislike_reason,
                dislike_feedback_text=dislike_feedback_text
            )
            session.add(interaction)
            await session.flush()
            return interaction, None
    
    async def get_user_dislikes(
        self,
        user_id: str,
        session: AsyncSession | None = None
    ) -> List[UserOpportunityInteractionOrm]:
        """Get all dislike interactions for a user."""
        stmt = select(UserOpportunityInteractionOrm).where(
            and_(
                UserOpportunityInteractionOrm.user_id == user_id,
                UserOpportunityInteractionOrm.interaction_type == 'dislike'
            )
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return list((await s.execute(stmt)).scalars().all())
    
    async def get_user_likes(
        self,
        user_id: str,
        session: AsyncSession | None = None
    ) -> List[UserOpportunityInteractionOrm]:
        """Get all like interactions for a user."""
        stmt = select(UserOpportunityInteractionOrm).where(
            and_(
                UserOpportunityInteractionOrm.user_id == user_id,
                UserOpportunityInteractionOrm.interaction_type == 'like'
            )
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return list((await s.execute(stmt)).scalars().all())
    
    async def get_user_viewed_opportunities(
        self,
        user_id: str,
        opportunity_ids: List[str] | None = None,
        session: AsyncSession | None = None
    ) -> set[str]:
        """Get set of opportunity IDs that the user has viewed."""
        stmt = select(UserOpportunityInteractionOrm.opportunity_id).where(
            and_(
                UserOpportunityInteractionOrm.user_id == user_id,
                UserOpportunityInteractionOrm.interaction_type == 'view'
            )
        )
        if opportunity_ids:
            stmt = stmt.where(UserOpportunityInteractionOrm.opportunity_id.in_(opportunity_ids))
        
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return set((await s.execute(stmt)).scalars().all())
    
    async def track_view(
        self,
        user_id: str,
        opportunity_id: str,
        session: AsyncSession | None = None
    ) -> UserOpportunityInteractionOrm:
        """Track that a user viewed an opportunity."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id,
                    UserOpportunityInteractionOrm.interaction_type == 'view'
                )
            ).with_for_update()

            existing = (await s.execute(stmt)).scalar_one_or_none()
            if existing:
                setattr(existing, 'created_at', utc_now())
                await s.flush()
                return existing
            else:
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type='view'
                )
                s.add(interaction)
                await s.flush()
                return interaction

    async def track_click(
        self,
        user_id: str,
        opportunity_id: str,
        session: AsyncSession | None = None
    ) -> UserOpportunityInteractionOrm:
        """Track that a user clicked on an opportunity."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id,
                    UserOpportunityInteractionOrm.interaction_type == 'click'
                )
            ).with_for_update()

            existing = (await s.execute(stmt)).scalar_one_or_none()
            if existing:
                setattr(existing, 'created_at', utc_now())
                await s.flush()
                return existing
            else:
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type='click'
                )
                s.add(interaction)
                await s.flush()
                return interaction
    
    async def get_user_interactions_for_opportunities(
        self,
        user_id: str,
        opportunity_ids: List[str],
        session: AsyncSession | None = None
    ) -> Dict[str, UserOpportunityInteractionOrm]:
        """Get user interactions (like/dislike/bookmark only) for multiple opportunities."""
        if not opportunity_ids:
            return {}
        
        # Only fetch like/dislike interactions, not view interactions
        stmt = select(UserOpportunityInteractionOrm).where(
            and_(
                UserOpportunityInteractionOrm.user_id == user_id,
                UserOpportunityInteractionOrm.opportunity_id.in_(opportunity_ids),
                UserOpportunityInteractionOrm.interaction_type.in_(['like', 'dislike'])
            )
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            interactions = (await s.execute(stmt)).scalars().all()
            return {cast(str, interaction.opportunity_id): interaction for interaction in interactions}

    
    async def save_feedback(
        self,
        user_id: str,
        opportunity_id: str,
        rating: int | None = None,
        reason: str | None = None,
        session: AsyncSession | None = None
    ) -> UserOpportunityInteractionOrm:
        """Save feedback for an opportunity."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            stmt = select(UserOpportunityInteractionOrm).where(
                and_(
                    UserOpportunityInteractionOrm.user_id == user_id,
                    UserOpportunityInteractionOrm.opportunity_id == opportunity_id
                )
            ).with_for_update()
            
            existing = (await s.execute(stmt)).scalar_one_or_none()
            if existing:
                setattr(existing, 'feedback_rating', rating)
                setattr(existing, 'feedback_reason', reason)
                setattr(existing, 'feedback_timestamp', utc_now())
                if rating is not None:
                    if rating >= 4:
                        setattr(existing, 'interaction_type', "like")
                    elif rating <= 2:
                        setattr(existing, 'interaction_type', "dislike")
                await s.flush()
                return existing
            else:
                interaction_type = "like" if rating and rating >= 4 else ("dislike" if rating and rating <= 2 else "like")
                interaction = UserOpportunityInteractionOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id,
                    interaction_type=interaction_type,
                    feedback_rating=rating,
                    feedback_reason=reason,
                    feedback_timestamp=utc_now()
                )
                s.add(interaction)
                await s.flush()
                return interaction
    
    async def get_opportunity_interaction_counts(
        self,
        threshold_date: UTCDateTime | None = None,
        limit: int = 10,
        session: AsyncSession | None = None
    ) -> List[tuple[int, int]]:
        """Get opportunity interaction counts for trending calculation."""
        stmt = (
            select(
                UserOpportunityInteractionOrm.opportunity_id,
                func.count(UserOpportunityInteractionOrm.id).label('count')
            )
            .group_by(UserOpportunityInteractionOrm.opportunity_id)
        )
        if threshold_date:
            stmt = stmt.where(UserOpportunityInteractionOrm.created_at >= threshold_date)
        
        stmt = stmt.order_by(func.count(UserOpportunityInteractionOrm.id).desc()).limit(limit)
        
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            rows = (await s.execute(stmt)).all()
            return [(int(opp_id), count) for opp_id, count in rows]
