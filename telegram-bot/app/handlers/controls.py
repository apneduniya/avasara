"""
Notification control handlers for Telegram bot.

Allows users to pause/resume notifications and set frequency preferences.
"""

from aiogram import types
from aiogram.filters import Command

from app.bot_controller.router import Router
from app.services.server.user import UserService
from app.core.logging import logger
from app.core.config import config

controls_router = Router(name=__name__)
user_service = UserService()


@controls_router.register(
    command="pause",
    description="Pause all notifications",
)
async def pause_notifications(message: types.Message):
    """Pause all notifications for the user."""
    username = message.from_user.username if message.from_user else None
    
    if not username:
        return [
            "❌ Unable to pause notifications.",
            "Please set a Telegram username in your Telegram settings first."
        ]
    
    try:
        # Call backend API to update preferences
        success = user_service.update_notification_preferences(
            telegram_username=username,
            notifications_paused=True
        )
        
        if success:
            return [
                "⏸️ *Notifications paused*",
                "",
                "You won't receive alerts until you send /resume",
                "Your preferences and matches are saved.",
            ]
        else:
            return [
                "❌ Failed to pause notifications.",
                "Please make sure you're registered at {frontend_url}".format(frontend_url=config.FRONTEND_URL)
            ]
    except Exception as e:
        logger.error(f"Error pausing notifications for {username}: {e}", exc_info=True)
        return [
            "❌ An error occurred while pausing notifications.",
            "Please try again later or contact support."
        ]


@controls_router.register(
    command="resume",
    description="Resume notifications",
)
async def resume_notifications(message: types.Message):
    """Resume notifications for the user."""
    username = message.from_user.username if message.from_user else None
    
    if not username:
        return [
            "❌ Unable to resume notifications.",
            "Please set a Telegram username in your Telegram settings first."
        ]
    
    try:
        # Call backend API to update preferences
        success = user_service.update_notification_preferences(
            telegram_username=username,
            notifications_paused=False
        )
        
        if success:
            return [
                "▶️ *Notifications resumed*",
                "",
                "You'll start receiving relevant opportunities again.",
            ]
        else:
            return [
                "❌ Failed to resume notifications.",
                "Please make sure you're registered at {frontend_url}".format(frontend_url=config.FRONTEND_URL)
            ]
    except Exception as e:
        logger.error(f"Error resuming notifications for {username}: {e}", exc_info=True)
        return [
            "❌ An error occurred while resuming notifications.",
            "Please try again later or contact support."
        ]


@controls_router.register(
    command="frequency",
    description="Show notification frequency options",
)
async def show_frequency_options(message: types.Message):
    """Show notification frequency options."""
    return [
        "⚙️ *Choose your notification frequency:*",
        "",
        "/daily - Daily digest (1 message/day)",
        "/realtime - Instant alerts (as they come)",
        "/weekly - Weekly summary (1 message/week)",
        "",
        "Current: Real-time",
    ]


@controls_router.register(
    command="daily",
    description="Switch to daily digest",
)
async def set_daily_frequency(message: types.Message):
    """Switch to daily digest notifications."""
    username = message.from_user.username if message.from_user else None
    
    if not username:
        return [
            "❌ Unable to change frequency.",
            "Please set a Telegram username in your Telegram settings first."
        ]
    
    try:
        success = user_service.update_notification_preferences(
            telegram_username=username,
            notification_frequency="daily"
        )
        
        if success:
            return [
                "✅ Switched to daily digest.",
                "You'll get 1 summary every morning at 9 AM.",
            ]
        else:
            return [
                "❌ Failed to change frequency.",
                "Please try again later."
            ]
    except Exception as e:
        logger.error(f"Error setting daily frequency for {username}: {e}", exc_info=True)
        return [
            "❌ An error occurred.",
            "Please try again later."
        ]


@controls_router.register(
    command="realtime",
    description="Switch to real-time alerts",
)
async def set_realtime_frequency(message: types.Message):
    """Switch to real-time notifications."""
    username = message.from_user.username if message.from_user else None
    
    if not username:
        return [
            "❌ Unable to change frequency.",
            "Please set a Telegram username in your Telegram settings first."
        ]
    
    try:
        success = user_service.update_notification_preferences(
            telegram_username=username,
            notification_frequency="realtime"
        )
        
        if success:
            return [
                "✅ Switched to real-time alerts.",
                "You'll be notified immediately when opportunities match your skills.",
            ]
        else:
            return [
                "❌ Failed to change frequency.",
                "Please try again later."
            ]
    except Exception as e:
        logger.error(f"Error setting realtime frequency for {username}: {e}", exc_info=True)
        return [
            "❌ An error occurred.",
            "Please try again later."
        ]


@controls_router.register(
    command="weekly",
    description="Switch to weekly summary",
)
async def set_weekly_frequency(message: types.Message):
    """Switch to weekly summary notifications."""
    username = message.from_user.username if message.from_user else None
    
    if not username:
        return [
            "❌ Unable to change frequency.",
            "Please set a Telegram username in your Telegram settings first."
        ]
    
    try:
        success = user_service.update_notification_preferences(
            telegram_username=username,
            notification_frequency="weekly"
        )
        
        if success:
            return [
                "✅ Switched to weekly summary.",
                "You'll get 1 digest every Monday at 9 AM.",
            ]
        else:
            return [
                "❌ Failed to change frequency.",
                "Please try again later."
            ]
    except Exception as e:
        logger.error(f"Error setting weekly frequency for {username}: {e}", exc_info=True)
        return [
            "❌ An error occurred.",
            "Please try again later."
        ]

