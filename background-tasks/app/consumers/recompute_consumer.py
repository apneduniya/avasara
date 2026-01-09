import logging
from typing import Dict, Any

from recompute import RecomputeForYouService
from shared.queues import RecomputeForUserPayload

logger = logging.getLogger(__name__)


class RecomputeConsumer:
    """Consumer for background.recompute_for_user queue"""
    
    def __init__(self):
        self.recompute_service = RecomputeForYouService()
    
    async def process_message(self, message: Dict[str, Any]):
        """Process recompute message"""
        try:
            payload = RecomputeForUserPayload(**message)
            logger.info(f"Processing recompute for user {payload.user_id}, reason: {payload.reason}")
            
            # Trigger recompute
            await self.recompute_service.recompute_for_user(payload.user_id)
            
            logger.info(f"✅ Recompute complete for user {payload.user_id}")
            
        except Exception as e:
            logger.error(f"Error processing recompute: {e}", exc_info=True)
            raise
