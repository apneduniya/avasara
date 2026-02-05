from enum import Enum

from app.core.config import config


class UserAPIRoutes(Enum):
    """API routes for user-related operations"""
    BASE = config.API_URL

    # Store chat_id when user starts the bot
    UPDATE_TELEGRAM_CHAT_ID = "/notifications/telegram/chat-id"
    
    # Retrieve chat_id for sending notifications
    GET_CHAT_ID_BY_USERNAME = "/notifications/telegram/chat-id"
    
    # Notification preferences
    UPDATE_NOTIFICATION_PREFERENCES = "/notifications/telegram/preferences"
    GET_NOTIFICATION_PREFERENCES = "/notifications/telegram/preferences"


class OpportunityAPIRoutes(Enum):
    """API routes for opportunity-related operations"""
    BASE = config.API_URL
    
    # Feedback
    SUBMIT_FEEDBACK = "/opportunities/{opportunity_id}/feedback"

