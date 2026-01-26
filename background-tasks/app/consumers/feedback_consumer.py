"""
Feedback Consumer - Processes user interaction events.

Consumes from: background.process_feedback
Persists: likes, dislikes, views to database
"""

import logging
from typing import Dict, Any

from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from app.repository.opportunity import OpportunityRepository
from shared.queues import ProcessFeedbackPayload
from shared.schemas.user_opportunity_interaction import UserOpportunityInteractionSchema

logger = logging.getLogger(__name__)


class FeedbackConsumer:
    """
    Consumer for background.process_feedback queue.
    
    Handles user interactions with opportunities:
    - Likes: Positive signal for ranking
    - Dislikes: Negative signal with optional reason
    - Views: Implicit interest tracking
    """
    
    def __init__(self):
        self.interaction_repo = UserOpportunityInteractionRepository()
        self.opportunity_repo = OpportunityRepository()
    
    async def process_message(self, message: Dict[str, Any]) -> None:
        """
        Process a feedback message from the queue.
        
        Args:
            message: Raw message dict from RabbitMQ
        """
        try:
            # Parse and validate payload
            payload = ProcessFeedbackPayload(**message)
            
            logger.info(
                f"Processing feedback: user={payload.user_id}, "
                f"opportunity={payload.opportunity_id}, "
                f"type={payload.interaction_type}"
            )
            
            # Persist interaction to database if not skipped
            if not payload.skip_persistence:
                if payload.interaction_type == "view":
                    await self._handle_view(payload)
                elif payload.interaction_type == "like":
                    await self._handle_like(payload)
                elif payload.interaction_type == "dislike":
                    await self._handle_dislike(payload)
                else:
                    logger.warning(f"Unknown interaction type: {payload.interaction_type}")
                    return
            else:
                # Still update counts even if persistence is skipped
                logger.info(f"Persistence skipped for {payload.interaction_type}, updating counts only")
                if payload.interaction_type == "like":
                    await self._handle_like_counts_only(payload)
                elif payload.interaction_type == "dislike":
                    await self._handle_dislike_counts_only(payload)
            
            logger.info(
                f"✅ Feedback persisted: user={payload.user_id}, "
                f"opportunity={payload.opportunity_id}"
            )
            
        except Exception as e:
            logger.error(f"Error processing feedback: {e}", exc_info=True)
            raise  # Re-raise to trigger DLQ routing
    
    async def _handle_view(self, payload: ProcessFeedbackPayload) -> None:
        """Track opportunity view."""
        # Check if any interaction exists (view is weakest signal, don't overwrite)
        existing = await self.interaction_repo.get_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id)
        )
        
        if existing:
            logger.debug(f"View skipped (existing interaction): {payload.user_id} -> {payload.opportunity_id}")
            return

        # Track view in interaction table
        await self.interaction_repo.track_view(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id)
        )
        
        # Increment view count on opportunity
        await self.opportunity_repo.increment_interaction_counts(
            opportunity_id=payload.opportunity_id,
            field="view_count",
            amount=1
        )
    
    async def _handle_like(self, payload: ProcessFeedbackPayload) -> None:
        """Handle like interaction (toggle behavior)."""
        # Get existing state before toggle
        existing = await self.interaction_repo.get_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id)
        )
        if existing:
            existing_schema = UserOpportunityInteractionSchema.from_orm_entity(existing)
        
        # Perform toggle
        result = await self.interaction_repo.toggle_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id),
            interaction_type="like"
        )
        
        # Update counts based on state change
        if not existing:
            # New interaction (Created as like)
            if result:
                await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "like_count", 1)
        elif existing and existing_schema.interaction_type == "like":
            # Toggled off (Deleted like)
            if not result:
                await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "like_count", -1)
        elif existing and existing_schema.interaction_type == "dislike":
            # Switched from dislike to like (Updated type)
            if result:
                # Update counts: decrement dislike, increment like
                await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "dislike_count", -1)
                await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "like_count", 1)
            
    async def _handle_dislike(self, payload: ProcessFeedbackPayload) -> None:
        """Handle dislike interaction with optional reason."""
        # Get existing state
        existing = await self.interaction_repo.get_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id)
        )
        if existing:
            existing_schema = UserOpportunityInteractionSchema.from_orm_entity(existing)
        
        # Perform toggle/update
        result = await self.interaction_repo.toggle_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id),
            interaction_type="dislike"
        )
        
        # If it was an update (not toggle off), ensure dislike details are saved
        if result:
            await self.interaction_repo.save_or_update_interaction(
                user_id=payload.user_id,
                opportunity_id=str(payload.opportunity_id),
                interaction_type="dislike",
                dislike_reason=payload.dislike_reason,
                dislike_feedback_text=payload.dislike_feedback_text
            )

        # Update counts
        if not existing:
            if result:
                await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "dislike_count", 1)
        elif existing and existing_schema.interaction_type == "dislike":
            if not result:
                await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "dislike_count", -1)
        elif existing and existing_schema.interaction_type == "like":
            if result:
                await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "like_count", -1)
                await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "dislike_count", 1)

    async def _handle_like_counts_only(self, payload: ProcessFeedbackPayload) -> None:
        """Update counts for like interaction based on current state (persistence skipped)."""
        existing = await self.interaction_repo.get_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id)
        )
        if existing:
            existing_schema = UserOpportunityInteractionSchema.from_orm_entity(existing)

        if not existing:
            # Toggled ON (New like)
            await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "like_count", 1)
        elif existing and existing_schema.interaction_type == "like":
            # Toggled OFF (Deleted like)
            await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "like_count", -1)
        elif existing and existing_schema.interaction_type == "dislike":
            # Switched from dislike to like
            await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "dislike_count", -1)
            await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "like_count", 1)

    async def _handle_dislike_counts_only(self, payload: ProcessFeedbackPayload) -> None:
        """Update counts for dislike interaction based on current state (persistence skipped)."""
        existing = await self.interaction_repo.get_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id)
        )
        if existing:
            existing_schema = UserOpportunityInteractionSchema.from_orm_entity(existing)

        if not existing:
            # Toggled ON (New dislike)
            await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "dislike_count", 1)
        elif existing and existing_schema.interaction_type == "dislike":
            # Toggled OFF (Deleted dislike)
            await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "dislike_count", -1)
        elif existing and existing_schema.interaction_type == "like":
            # Switched from like to dislike
            await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "like_count", -1)
            await self.opportunity_repo.increment_interaction_counts(payload.opportunity_id, "dislike_count", 1)

