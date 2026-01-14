from enum import Enum

from app.core.config import config


class TelegramAPIRoutes(Enum):
    """
    Enum for telegram API routes
    """

    BASE = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}"

    SEND_MESSAGE = "/sendMessage"
    GET_ME = "/getMe"
    GET_UPDATES = "/getUpdates"


# Import UserAPIRoutes from server/routes.py to avoid duplication
from app.services.server.routes import UserAPIRoutes, OpportunityAPIRoutes

__all__ = ["TelegramAPIRoutes", "UserAPIRoutes", "OpportunityAPIRoutes"]
