"""
User interaction service for handling likes/dislikes.
"""

import logging
from typing import cast
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from app.repository.user_bookmark import UserBookmarkRepository
from shared.schemas.dislike_request import DislikeRequestSchema
from app.service.core.queue_publisher import QueuePublisher
from app.repository.opportunity import OpportunityRepository

logger = logging.getLogger(__name__)


class UserInteractionService:
    """Service for handling user opportunity interactions."""
    
    def __init__(self):
        self.interaction_repository = UserOpportunityInteractionRepository()
        self.bookmark_repository = UserBookmarkRepository()
        self.queue_publisher = QueuePublisher()
        self.opportunity_repository = OpportunityRepository()
    
    async def like_opportunity(
        self,
        user_id: str,
        opportunity_id: str,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> str | None:
        """
        Handle user liking an opportunity.
        API only verifies existence and enqueues the heavy lifting.
        """
        try:
            # 1. Just verify opportunity exists
            opportunity = await self.opportunity_repository.get_by_id(int(opportunity_id), session=session)
            if not opportunity:
                raise ValueError("Opportunity not found")
            
            # 2. Trigger background processing (Source of Truth for interactions)
            background_tasks.add_task(
                self.queue_publisher.publish_feedback_job,
                user_id=user_id,
                opportunity_id=int(opportunity_id),
                interaction_type="like",
                skip_persistence=False # BG task will handle it
            )
            
            # Return optimistic state
            return "like"
        except Exception as e:
            logger.error(f"Error handling like for user {user_id}, opportunity {opportunity_id}: {e}")
            raise

    async def bookmark_opportunity(
        self,
        user_id: str,
        opportunity_id: str,
        session: AsyncSession | None = None
    ) -> str | None:
        """
        Handle user bookmarking an opportunity.
        Performs toggle and count update synchronously.
        """
        try:
            # 1. Just verify opportunity exists
            opportunity = await self.opportunity_repository.get_by_id(int(opportunity_id), session=session)
            if not opportunity:
                raise ValueError("Opportunity not found")
            
            # 2. Toggle bookmark in database
            is_bookmarked = await self.bookmark_repository.toggle_bookmark(
                user_id=user_id,
                opportunity_id=opportunity_id,
                session=session
            )
            
            # 3. Update bookmark count on opportunity
            await self.opportunity_repository.increment_interaction_counts(
                opportunity_id=int(opportunity_id),
                field="bookmark_count",
                amount=1 if is_bookmarked else -1,
                session=session
            )
            
            # Return state
            return "bookmark" if is_bookmarked else None
        except Exception as e:
            logger.error(f"Error handling bookmark for user {user_id}, opportunity {opportunity_id}: {e}")
            raise

    async def dislike_opportunity(
        self,
        user_id: str,
        opportunity_id: str,
        dislike_data: DislikeRequestSchema,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> str | None:
        """
        Handle user disliking an opportunity.
        API only verifies existence and enqueues the heavy lifting.
        """
        try:
            # 1. Just verify opportunity exists
            opportunity = await self.opportunity_repository.get_by_id(int(opportunity_id), session=session)
            if not opportunity:
                raise ValueError("Opportunity not found")
            
            # 2. Trigger background processing (Source of Truth for interactions)
            background_tasks.add_task(
                self.queue_publisher.publish_feedback_job,
                user_id=user_id,
                opportunity_id=int(opportunity_id),
                interaction_type="dislike",
                dislike_reason=dislike_data.dislike_reason,
                dislike_feedback_text=dislike_data.dislike_feedback_text,
                skip_persistence=False # BG task will handle it
            )
            
            # Return optimistic state
            return "dislike"
        except Exception as e:
            logger.error(f"Error handling dislike for user {user_id}, opportunity {opportunity_id}: {e}")
            raise


    async def save_feedback(
        self,
        user_id: str,
        opportunity_id: str,
        rating: int,
        reason: str,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> str:
        """Handle user saving feedback (coming from Telegram bot) for an opportunity."""
        try:
            background_tasks.add_task(
                self.queue_publisher.publish_feedback_job,
                user_id=user_id,
                opportunity_id=int(opportunity_id),
                interaction_type="like" if rating >= 4 else "dislike" if rating <= 2 else "like",
                dislike_reason=reason,
                dislike_feedback_text=None,
            )
            return "like" if rating >= 4 else "dislike"
        except Exception as e:
            logger.error(f"Error saving feedback for user {user_id}, opportunity {opportunity_id}: {e}")
            raise

    async def track_opportunity_view(
        self,
        user_id: str,
        opportunity_id: str,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> str | None:
        """
        Handle user tracking an opportunity view.
        API only verifies existence and enqueues the heavy lifting.
        """
        try:
            # 1. Just verify opportunity exists
            opportunity = await self.opportunity_repository.get_by_id(int(opportunity_id), session=session)
            if not opportunity:
                raise ValueError("Opportunity not found")

            # 2. Trigger background processing (Source of Truth for interactions)
            background_tasks.add_task(
                self.queue_publisher.publish_feedback_job,
                user_id=user_id,
                opportunity_id=int(opportunity_id),
                interaction_type="view",
                skip_persistence=False # BG task will handle it
            )

            # Return optimistic state
            return "view"
        except Exception as e:
            logger.error(f"Error handling view for user {user_id}, opportunity {opportunity_id}: {e}")
            raise

    async def track_opportunity_click(
        self,
        user_id: str,
        opportunity_id: str,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> str | None:
        """
        Handle user tracking an opportunity click.
        API only verifies existence and enqueues the heavy lifting.
        """
        try:
            # 1. Just verify opportunity exists
            opportunity = await self.opportunity_repository.get_by_id(int(opportunity_id), session=session)
            if not opportunity:
                raise ValueError("Opportunity not found")

            # 2. Trigger background processing (Source of Truth for interactions)
            background_tasks.add_task(
                self.queue_publisher.publish_feedback_job,
                user_id=user_id,
                opportunity_id=int(opportunity_id),
                interaction_type="click",
                skip_persistence=False # BG task will handle it
            )

            # Return optimistic state
            return "click"
        except Exception as e:
            logger.error(f"Error handling click for user {user_id}, opportunity {opportunity_id}: {e}")
            raise

    async def get_user_interactions_for_opportunities(
        self,
        user_id: str,
        opportunity_ids: list[str],
        session: AsyncSession | None = None
    ) -> dict[str, dict[str, str | bool | None]]:
        """Fetch interaction details (like/dislike, bookmark) for a list of opportunities."""
        try:
            # Fetch sentiment interactions (like/dislike)
            interactions = await self.interaction_repository.get_user_interactions_for_opportunities(
                user_id=user_id,
                opportunity_ids=opportunity_ids,
                session=session
            )
            
            # Fetch bookmarks
            bookmarks = await self.bookmark_repository.get_user_bookmarks(
                user_id=user_id,
                opportunity_ids=opportunity_ids,
                session=session
            )
            
            result = {}
            for opp_id in opportunity_ids:
                inter = interactions.get(opp_id)
                result[opp_id] = {
                    "interaction_type": cast(str | None, inter.interaction_type) if inter else None,
                    "dislike_reason": cast(str | None, inter.dislike_reason) if inter else None,
                    "is_bookmarked": opp_id in bookmarks
                }
            return result
        except Exception as e:
            logger.error(f"Error fetching interactions for user {user_id}: {e}")
            return {}