"""
User interaction service for handling likes/dislikes.
"""

import logging
from typing import cast
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from shared.schemas.dislike_request import DislikeRequestSchema
from app.service.core.queue_publisher import QueuePublisher

logger = logging.getLogger(__name__)


class UserInteractionService:
    """Service for handling user opportunity interactions."""
    
    def __init__(self):
        self.interaction_repository = UserOpportunityInteractionRepository()
        self.queue_publisher = QueuePublisher()
    
    async def like_opportunity(
        self,
        user_id: str,
        opportunity_id: str,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> str | None:
        """Handle user liking an opportunity using toggle logic."""
        try:
            # Synchronously toggle interaction in DB
            result = await self.interaction_repository.toggle_interaction(
                user_id=user_id,
                opportunity_id=opportunity_id,
                interaction_type="like",
                session=session
            )
            
            # Get new interaction type
            new_interaction = cast(str | None, result.interaction_type) if result else None
            
            # Trigger background recompute for feedback
            background_tasks.add_task(
                self.queue_publisher.publish_feedback_job,
                user_id=user_id,
                opportunity_id=int(opportunity_id),
                interaction_type="like",
                skip_persistence=True # Tell consumer not to toggle again
            )
            
            return new_interaction
        except Exception as e:
            logger.error(f"Error handling like for user {user_id}, opportunity {opportunity_id}: {e}")
            raise
    
    async def dislike_opportunity(
        self,
        user_id: str,
        opportunity_id: str,
        dislike_data: DislikeRequestSchema,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> str | None:
        """Handle user disliking an opportunity using toggle logic."""
        try:
            # Synchronously toggle interaction in DB
            result = await self.interaction_repository.toggle_interaction(
                user_id=user_id,
                opportunity_id=opportunity_id,
                interaction_type="dislike",
                dislike_reason=dislike_data.dislike_reason,
                dislike_feedback_text=dislike_data.dislike_feedback_text,
                session=session
            )
            
            # Get new interaction type
            new_interaction = cast(str | None, result.interaction_type) if result else None
            
            # Trigger background recompute for feedback
            background_tasks.add_task(
                self.queue_publisher.publish_feedback_job,
                user_id=user_id,
                opportunity_id=int(opportunity_id),
                interaction_type="dislike",
                dislike_reason=dislike_data.dislike_reason,
                dislike_feedback_text=dislike_data.dislike_feedback_text,
                skip_persistence=True # Tell consumer not to toggle again
            )
            
            return new_interaction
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
        session: AsyncSession | None = None
    ) -> None:
        """Handle user tracking an opportunity view."""
        try:
            await self.interaction_repository.track_view(
                user_id=user_id,
                opportunity_id=opportunity_id,
                session=session
            )
        except Exception as e:
            logger.error(f"Error tracking opportunity view for user {user_id}, opportunity {opportunity_id}: {e}")
            raise