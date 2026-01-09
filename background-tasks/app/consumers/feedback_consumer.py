import logging
from typing import Dict, Any

from repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from shared.queues import ProcessFeedbackPayload
from infra.rabbitmq import RabbitMQClient

logger = logging.getLogger(__name__)


class FeedbackConsumer:
    """Consumer for background.process_feedback queue"""
    
    def __init__(self):
        self.interaction_repo = UserOpportunityInteractionRepository()
        self.rabbitmq = RabbitMQClient()
    
    async def process_message(self, message: Dict[str, Any]):
        """Process feedback message"""
        try:
            payload = ProcessFeedbackPayload(**message)
            logger.info(
                f"Processing feedback: user={payload.user_id}, "
                f"opportunity={payload.opportunity_id}, type={payload.interaction_type}"
            )
            
            # Save interaction to database
            await self.interaction_repo.create_or_update_interaction(
                user_id=payload.user_id,
                opportunity_id=str(payload.opportunity_id),
                interaction_type=payload.interaction_type,
                dislike_reason=payload.dislike_reason,
                dislike_feedback_text=payload.dislike_feedback_text
            )
            
            logger.info(f"✅ Feedback processed for user {payload.user_id}")
            
            # TODO: Trigger re-ranking if needed based on feedback
            # For now, just save the interaction
            
        except Exception as e:
            logger.error(f"Error processing feedback: {e}", exc_info=True)
            raise
