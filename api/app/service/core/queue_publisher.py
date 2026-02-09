"""
Queue publisher helper for API server.

Provides convenient methods to publish jobs to worker queues.
The API should be thin - it publishes jobs to queues and lets 
background workers handle the heavy lifting.
"""

from typing import Optional

from app.core.logging import logger
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage
from shared.queues import RecomputeForUserPayload, ProcessFeedbackPayload, WelcomeMatchPayload
from shared.events import BACKGROUND_RECOMPUTE_FOR_USER, BACKGROUND_PROCESS_FEEDBACK, BACKGROUND_WELCOME_MATCH


class QueuePublisher:
    """
    Helper class for publishing jobs to worker queues.
    
    This keeps the API layer thin by delegating heavy processing
    to background workers via RabbitMQ.
    """
    
    def __init__(self):
        self.rabbitmq_client = RabbitMQClient()
    
    async def publish_welcome_match_job(
        self,
        user_id: str,
        channel_type: str,
        is_first_connection: bool = False
    ) -> None:
        """
        Publish a welcome match job for a user who newly connected a channel.
        
        Args:
            user_id: User ID
            channel_type: 'telegram' or 'whatsapp'
            is_first_connection: Whether this is the first time the user connects a channel
        """
        payload = WelcomeMatchPayload(
            user_id=user_id,
            channel_type=channel_type,
            is_first_connection=is_first_connection
        )
        
        message = RabbitMQMessage(
            body=payload.model_dump(mode='json'),
            routing_key=BACKGROUND_WELCOME_MATCH,
        )
        
        await self.rabbitmq_client.publish(message)
        logger.info(f"Published welcome match job for user {user_id} ({channel_type})")

    async def publish_recompute_job(
        self,
        user_id: str,
        reason: str = "no_ranked_opportunities",
        change_type: Optional[str] = None,
    ) -> None:
        """
        Publish a recompute job for a user.
        
        The background-tasks worker will handle the actual recomputation.
        
        Args:
            user_id: User ID to recompute for
            reason: Reason for recompute (e.g., 'no_ranked_opportunities', 'user_interaction', 'profile_update')
            change_type: For profile updates: 'skills' or 'preferences'
        """
        # Build reason string with change type if provided
        full_reason = reason
        if change_type and reason == "profile_update":
            full_reason = f"profile_update_{change_type}"
        
        payload = RecomputeForUserPayload(
            user_id=user_id,
            reason=full_reason,
        )
        
        message = RabbitMQMessage(
            body=payload.model_dump(mode='json'),
            routing_key=BACKGROUND_RECOMPUTE_FOR_USER,
        )
        
        await self.rabbitmq_client.publish(message)
        logger.debug(f"Published recompute job for user {user_id} (reason: {full_reason})")
    
    async def publish_feedback_job(
        self,
        user_id: str,
        opportunity_id: int,
        interaction_type: str,
        previous_interaction_type: Optional[str] = None,
        dislike_reason: Optional[str] = None,
        dislike_feedback_text: Optional[str] = None,
        skip_persistence: bool = False,
    ) -> None:
        """
        Publish a feedback processing job.
        
        The background-tasks worker will persist the feedback and
        update recommendations accordingly.
        
        Args:
            user_id: User ID
            opportunity_id: Opportunity ID
            interaction_type: 'like' or 'dislike'
            previous_interaction_type: What the interaction was before this action
            dislike_reason: Optional dislike reason
            dislike_feedback_text: Optional text feedback
            skip_persistence: If true, consumer skips DB update (persistence handled by API)
        """
        payload = ProcessFeedbackPayload(
            user_id=user_id,
            opportunity_id=opportunity_id,
            interaction_type=interaction_type,
            previous_interaction_type=previous_interaction_type,
            dislike_reason=dislike_reason,
            dislike_feedback_text=dislike_feedback_text,
            skip_persistence=skip_persistence,
        )
        
        message = RabbitMQMessage(
            body=payload.model_dump(mode='json'),
            routing_key=BACKGROUND_PROCESS_FEEDBACK,
        )
        
        await self.rabbitmq_client.publish(message)
        logger.debug(f"Published feedback job for user {user_id}, opportunity {opportunity_id}")
