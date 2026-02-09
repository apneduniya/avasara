from abc import ABC, abstractmethod
from typing import Any
import logging

from shared.queues import NotificationIntentPayload

logger = logging.getLogger(__name__)

class BaseDeliveryHandler(ABC):
    """Base class for all notification delivery handlers."""
    
    @abstractmethod
    async def deliver(
        self, 
        user: Any, 
        opportunity: Any | None, 
        message_text: str, 
        payload: NotificationIntentPayload,
        tracking_params: dict[str, str] | None = None
    ) -> bool:
        """Deliver the notification.
        
        Returns:
            bool: True if delivery was successful/dispatched, False otherwise.
        """
        pass
