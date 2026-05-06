import logging
from typing import Dict

from shared.schemas.users_profile import UserProfileSchema
from shared.schemas.opportunity import OpportunitySchema
from shared.queues import NotificationIntentPayload
from infra.rabbitmq import RabbitMQClient
from .base import BaseDeliveryHandler
from .telegram import TelegramDeliveryHandler
from .whatsapp import WhatsAppDeliveryHandler
from .poke import PokeDeliveryHandler
from app.service.monitoring import NotifierMonitor

logger = logging.getLogger(__name__)

class DeliveryDispatcher:
    """Dispatches notifications to the user's preferred delivery channel."""

    def __init__(self, rabbitmq: RabbitMQClient):
        self.rabbitmq = rabbitmq
        # Initialize handlers by channel type
        self.handlers: Dict[str, BaseDeliveryHandler] = {
            'telegram': TelegramDeliveryHandler(rabbitmq),
            'whatsapp': WhatsAppDeliveryHandler(rabbitmq),
            'poke': PokeDeliveryHandler(),
        }

    async def dispatch(
        self,
        user: UserProfileSchema,
        opportunity: OpportunitySchema | None,
        message_text: str,
        payload: NotificationIntentPayload,
        tracking_params: dict[str, str] | None = None
    ) -> int:
        """Dispatch notification to the user's preferred channel.

        Returns:
            int: Number of channels the notification was dispatched to (0 or 1).
        """
        # Get preferred channel from user profile
        delivery_channel = user.opportunity_delivery_channel
        if not delivery_channel or not delivery_channel.preferred_channel:
            logger.debug(f"User {user.user_id} has no preferred delivery channel configured")
            return 0

        preferred_channel = delivery_channel.preferred_channel
        handler = self.handlers.get(preferred_channel)

        if not handler:
            logger.error(f"Unknown delivery channel '{preferred_channel}' for user {user.user_id}")
            return 0

        try:
            if await handler.deliver(user, opportunity, message_text, payload, tracking_params):
                # Send Discord notification for sent notification
                try:
                    title = opportunity.title if opportunity else "Notification"
                    await NotifierMonitor.notify_notification_sent(
                        email=user.email,
                        title=title
                    )
                except Exception as discord_err:
                    logger.warning(f"Failed to send Discord notification for sent notification: {discord_err}")
                return 1
        except Exception as e:
            logger.error(f"Error in delivery handler {handler.__class__.__name__}: {e}", exc_info=True)

        return 0
