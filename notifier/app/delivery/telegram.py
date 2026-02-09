import logging
from typing import cast

from shared.queues import OpportunityNotificationPayload, NotificationIntentPayload
from shared.events import OPPORTUNITY_NOTIFICATIONS
from infra.rabbitmq import RabbitMQClient, RabbitMQMessage
from .base import BaseDeliveryHandler
from shared.utils.opportunity_link import get_custom_opportunity_link
from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema


logger = logging.getLogger(__name__)

class TelegramDeliveryHandler(BaseDeliveryHandler):
    """Handles delivery via Telegram bot."""
    
    def __init__(self, rabbitmq: RabbitMQClient):
        self.rabbitmq = rabbitmq
        
    async def deliver(
        self, 
        user: UserProfileSchema, 
        opportunity: OpportunitySchema | None, 
        message_text: str, 
        payload: NotificationIntentPayload,
        tracking_params: dict[str, str] | None = None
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
            opportunity_id=payload.opportunity_id if payload.opportunity_id != 0 else None,
            slug=opportunity.slug if opportunity else None,
            title=opportunity.title if opportunity else None,
            matched_skills=payload.matched_skills,
            opportunity_type=payload.opportunity_type,
            location_match=payload.location_match,
            application_url=get_custom_opportunity_link(
                opportunity_id=cast(int, opportunity.id), 
                title=opportunity.title, 
                slug=opportunity.slug
            ) if opportunity else None,
            tracking_params=tracking_params or {}
        )
        
        await self.rabbitmq.publish(
            RabbitMQMessage(
                body=notification.model_dump(),
                routing_key=OPPORTUNITY_NOTIFICATIONS
            )
        )
        
        logger.info(f"✅ Telegram notification dispatched for user {user.user_id}")
        return True
