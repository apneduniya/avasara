from enum import Enum

from app.core.config import config


class UserAPIRoutes(Enum):
    """API routes for user-related operations"""
    BASE: str = config.API_URL

    # Store chat_id when user starts the bot
    UPDATE_TELEGRAM_CHAT_ID: str = "/users/update-telegram-chat-id"
    
    # Retrieve chat_id for sending notifications
    GET_CHAT_ID_BY_USERNAME: str = "/users/get-chat-id-by-username"
    
    # Notification preferences
    UPDATE_NOTIFICATION_PREFERENCES: str = "/users/preferences/notifications"
    GET_NOTIFICATION_PREFERENCES: str = "/users/preferences/notifications"


class OpportunityAPIRoutes(Enum):
    """API routes for opportunity-related operations"""
    BASE: str = config.API_URL
    
    # Feedback
    SUBMIT_FEEDBACK: str = "/opportunities/{opportunity_id}/feedback"

