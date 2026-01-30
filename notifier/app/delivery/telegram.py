import logging
from typing import Any

from shared.queues import OpportunityNotificationPayload, NotificationIntentPayload
from shared.events import OPPORTUNITY_NOTIFICATIONS
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage
from .base import BaseDeliveryHandler

logger = logging.getLogger(__name__)

class TelegramDeliveryHandler(BaseDeliveryHandler):
    """Handles delivery via Telegram bot."""
    
    def __init__(self, rabbitmq: RabbitMQClient):
        self.rabbitmq = rabbitmq
        
    async def deliver(
        self, 
        user: Any, 
        opportunity: Any, 
        message_text: str, 
        payload: NotificationIntentPayload
    ) -> bool:
        # Get user's telegram username from delivery channel
        telegram_username = None
        if user.opportunity_delivery_channel:
            telegram_username = user.opportunity_delivery_channel.telegram_username
            
        # Check if user has telegram enabled and has a username
        if not user.opportunity_delivery_channel or not user.opportunity_delivery_channel.is_telegram:
            logger.debug(f"Telegram not enabled for user {user.user_id}")
            return False
            
        if not telegram_username:
            logger.debug(f"User {user.user_id} has no telegram username, skipping telegram notification")
            return False
            
        # Publish to opportunity_notifications queue (for Telegram bot to handle)
        notification = OpportunityNotificationPayload(
            username=telegram_username,
            message=message_text,
            opportunity_id=payload.opportunity_id,
            slug=opportunity.slug,
            title=opportunity.title,
            matched_skills=payload.matched_skills,
            opportunity_type=payload.opportunity_type,
            location_match=payload.location_match,
            application_url=getattr(opportunity, 'know_more_link', None) or getattr(opportunity, 'application_url', None)
        )
        
        await self.rabbitmq.publish(
            RabbitMQMessage(
                body=notification.model_dump(),
                routing_key=OPPORTUNITY_NOTIFICATIONS
            )
        )
        
        logger.info(f"✅ Telegram notification dispatched for user {user.user_id}")
        return True
