from aiogram import types

from app.bot_controller.router import Router
from app.services.server.user import UserService
from app.core.config import config
from app.core.logging import logger
from app.utils.message_sender import MessageSender
from shared.messages.types import Platform


base_router = Router(name=__name__)
user_service = UserService()


@base_router.register(
    command="start",
    description="Start the bot and connect your account",
)
async def send_welcome(message: types.Message):
    """
    Handle /start command.
    
    If called with 'connect_telegram' parameter, stores the user's chat_id
    so they can receive opportunity notifications.
    
    If called without parameter, checks if user is already connected and
    shows appropriate message.
    """
    username = message.from_user.username if message.from_user else None
    chat_id = message.chat.id
    
    # Extract command parameter (e.g., /start connect_telegram)
    command_text = message.text or ""
    parts = command_text.split(maxsplit=1)
    parameter = parts[1] if len(parts) > 1 else None
    
    # Handle connect_telegram parameter
    if parameter == "connect_telegram":
        if not username:
            return ["❌ Cannot connect: Your Telegram account has no username set."]
        
        logger.info(f"User {username} (chat_id: {chat_id}) connecting Telegram via bot")
        
        # Try to update chat_id in user profile
        # If user doesn't exist on platform, this will fail
        success = user_service.update_telegram_chat_id(username, chat_id)
        
        if success:
            # Send the first touch connection message suite
            sender = MessageSender(platform=Platform.TELEGRAM)
            variables = {
                "username": username or "there",
                "frontend_url": config.FRONTEND_URL,
            }
            await sender.send_suite("first_touch_connection", chat_id, variables)
            # Return None so middleware doesn't try to send anything
            return None
        else:
            # Failed - either user doesn't exist or other error
            return [
                f"❌ Connection failed, {username}.",
                f"Make sure you're registered at {config.FRONTEND_URL} first.",
                "If you're registered and still see this error, please contact support."
            ]

    # Regular /start without parameter
    # Check if user is already connected
    if username and user_service.check_user_connected(username):
        # User is already connected
        return [
            f"Hello {username}! 👋",
            "You're already connected to Avasara Bot!",
            "",
            "You'll receive notifications about opportunities matching your skills.",
            "",
            f"Manage your settings at {config.FRONTEND_URL}/dashboard"
        ]
    
    # User is not connected - show setup instructions
    return [
        f"Hello {username}! 👋",
        "I'm the Avasara Bot - I send you personalized opportunity notifications.",
        "",
        f"To get started:",
        f"1. Register at {config.FRONTEND_URL}",
        f"2. Add your Telegram username in settings",
        f"3. Click 'Open Telegram Bot' to connect",
        "",
        "Then you'll receive notifications about opportunities matching your skills!"
    ]


@base_router.register(
    command="help",
    description="Show help information",
)
async def help_command(message: types.Message):
    """Show available commands and bot information."""
    return [
        "🤖 Avasara Bot Help",
        "",
        "I send you personalized opportunity notifications based on your skills.",
        "",
        "Available commands:",
        "/start - Connect your account",
        "/help - Show this help message",
        "",
        f"Get started at: {config.FRONTEND_URL}"
    ]




