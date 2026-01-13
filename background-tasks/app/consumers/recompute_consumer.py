"""
Recompute Consumer - Triggers personalized opportunity recalculation.

Consumes from: background.recompute_for_user
Triggers: Full opportunity ranking and cache refresh
"""

import logging
from typing import Dict, Any

from app.service.recompute import RecomputeForYouService
from shared.queues import RecomputeForUserPayload

logger = logging.getLogger(__name__)


class RecomputeConsumer:
    """
    Consumer for background.recompute_for_user queue.
    
    Handles cache recomputation requests triggered by:
    - Profile updates (skills changed)
    - Feedback threshold reached (many likes/dislikes)
    - Manual trigger (admin action)
    - Scheduled refresh (periodic cache invalidation)
    """
    
    def __init__(self):
        self.recompute_service = RecomputeForYouService()
    
    async def process_message(self, message: Dict[str, Any]) -> None:
        """
        Process a recompute request from the queue.
        
        Args:
            message: Raw message dict from RabbitMQ
        """
        try:
            # Parse and validate payload
            payload = RecomputeForUserPayload(**message)
            
            logger.info(
                f"Processing recompute: user={payload.user_id}, "
                f"reason={payload.reason}"
            )
            
            # Trigger full recomputation
            await self.recompute_service.recompute_for_user(
                user_id=payload.user_id,
                reason=payload.reason
            )
            
            logger.info(f"✅ Recompute complete for user {payload.user_id}")
            
        except Exception as e:
            logger.error(f"Error processing recompute: {e}", exc_info=True)
            raise  # Re-raise to trigger DLQ routing
