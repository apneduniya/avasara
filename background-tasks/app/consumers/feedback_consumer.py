"""
Feedback Consumer - Processes user interaction events.

Consumes from: background.process_feedback
Persists: likes, dislikes, views to database
"""

import logging
from typing import Dict, Any

from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from shared.queues import ProcessFeedbackPayload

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
            
            # Persist interaction to database
            if payload.interaction_type == "view":
                await self._handle_view(payload)
            elif payload.interaction_type == "like":
                await self._handle_like(payload)
            elif payload.interaction_type == "dislike":
                await self._handle_dislike(payload)
            else:
                logger.warning(f"Unknown interaction type: {payload.interaction_type}")
                return
            
            logger.info(
                f"✅ Feedback persisted: user={payload.user_id}, "
                f"opportunity={payload.opportunity_id}"
            )
            
        except Exception as e:
            logger.error(f"Error processing feedback: {e}", exc_info=True)
            raise  # Re-raise to trigger DLQ routing
    
    async def _handle_view(self, payload: ProcessFeedbackPayload) -> None:
        """Track opportunity view."""
        await self.interaction_repo.track_view(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id)
        )
    
    async def _handle_like(self, payload: ProcessFeedbackPayload) -> None:
        """Handle like interaction (toggle behavior)."""
        await self.interaction_repo.save_or_update_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id),
            interaction_type="like"
        )
    
    async def _handle_dislike(self, payload: ProcessFeedbackPayload) -> None:
        """Handle dislike interaction with optional reason."""
        await self.interaction_repo.save_or_update_interaction(
            user_id=payload.user_id,
            opportunity_id=str(payload.opportunity_id),
            interaction_type="dislike",
            dislike_reason=payload.dislike_reason,
            dislike_feedback_text=payload.dislike_feedback_text
        )
