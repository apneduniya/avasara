"""
Recompute Consumer - Triggers personalized opportunity recalculation.

Consumes from: background.recompute_for_user
Triggers: Full opportunity ranking and cache refresh
"""

import logging
from typing import Dict, Any

from shared.queues import RecomputeForUserPayload
from shared.events import RANK_OPPORTUNITY
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage
from app.service.ranking_trigger import RankingTriggerService
from app.service.debounce import RankingDebounceService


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
        self.rabbitmq = RabbitMQClient()
        self.trigger_service = RankingTriggerService()
    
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
            
            # Determine trigger type and handle debouncing
            should_trigger = True
            
            if payload.reason.startswith("profile_update_"):
                change_type = payload.reason.replace("profile_update_", "")
                should_trigger = await self.trigger_service.trigger_profile_change_recompute(
                    user_id=payload.user_id,
                    change_type=change_type
                )
            elif payload.reason.startswith("feedback_accumulated_"):
                feedback_count = int(payload.reason.split("_")[-1])
                should_trigger = await self.trigger_service.trigger_feedback_recompute(
                    user_id=payload.user_id,
                    feedback_count=feedback_count
                )
            elif payload.reason.startswith("new_opportunities_"):
                platform_name = payload.reason.replace("new_opportunities_", "")
                should_trigger = await self.trigger_service.trigger_scrape_recompute(
                    user_id=payload.user_id,
                    platform_name=platform_name
                )

            elif payload.reason == "no_ranked_opportunities":
                should_trigger = await self.trigger_service.trigger_no_ranked_opportunities_recompute(
                    user_id=payload.user_id,
                )
            else:
                # Manual or other triggers - no debouncing
                rank_payload = {
                    "user_id": payload.user_id,
                    "reason": payload.reason,
                    "recompute_type": "user_specific"
                }
                
                await self.rabbitmq.publish(
                    RabbitMQMessage(
                        body=rank_payload,
                        routing_key=RANK_OPPORTUNITY
                    )
                )
            
            if should_trigger:
                logger.info(f"✅ Recompute triggered for user {payload.user_id}")
            else:
                logger.info(f"⏸️ Recompute debounced for user {payload.user_id}")
            
        except Exception as e:
            logger.error(f"Error processing recompute: {e}", exc_info=True)
            raise  # Re-raise to trigger DLQ routing
