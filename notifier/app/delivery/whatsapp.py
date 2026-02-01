import logging
from typing import Any

from schemas.opportunity import OpportunitySchema
from schemas.users_profile import UserProfileSchema
from shared.queues import NotificationIntentPayload
from infra.rabbitmq import RabbitMQClient
from .base import BaseDeliveryHandler

logger = logging.getLogger(__name__)

class WhatsAppDeliveryHandler(BaseDeliveryHandler):
    """Handles delivery via WhatsApp Business API."""

    def __init__(self, rabbitmq: RabbitMQClient):
        self.rabbitmq = rabbitmq

    async def deliver(
        self,
        user: UserProfileSchema,
        opportunity: OpportunitySchema,
        message_text: str,
        payload: NotificationIntentPayload,
        tracking_params: dict[str, str] | None = None
    ) -> bool:
        """Deliver notification via WhatsApp.

        TODO: Implement WhatsApp Business API integration
        """
        # Get user's WhatsApp configuration
        delivery_channel = user.opportunity_delivery_channel
        if not delivery_channel:
            logger.debug(f"User {user.user_id} has no delivery channel configured")
            return False

        # Check if WhatsApp is enabled and configured
        if not delivery_channel.is_whatsapp:
            logger.debug(f"WhatsApp not enabled for user {user.user_id}")
            return False

        if not delivery_channel.whatsapp_phone_number:
            logger.debug(f"User {user.user_id} has no WhatsApp phone number configured")
            return False

        if not delivery_channel.whatsapp_verified:
            logger.debug(f"User {user.user_id} has not verified their WhatsApp number")
            return False

        # TODO: Implement WhatsApp Business API integration
        # This will involve:
        # 1. Getting WhatsApp Business API credentials
        # 2. Sending message via WhatsApp Business API
        # 3. Handling delivery confirmations/receipts

        logger.info(f"WhatsApp delivery not yet implemented for user {user.user_id} (phone: {delivery_channel.whatsapp_phone_number})")
        return False