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
            f"Hey {username}! 👋 We're already connected.",
            "",
            "I'm scouting for you in the background. I'll ping you as soon as I find something that matches your profile.",
            "",
            f"Want to update what I'm looking for? Head over to {config.FRONTEND_URL}/dashboard"
        ]
    
    # User is not connected - show setup instructions
    return [
        f"Hey {username}! 👋 I'm Avasara.",
        "I'm your personal scout, dedicated to finding the best opportunities for you while you focus on building.",
        "",
        "To get me working for you:",
        f"1. Register at {config.FRONTEND_URL}",
        f"2. Add your Telegram username in settings",
        f"3. Click 'Open Telegram Bot' to connect",
        "",
        "Once connected, I'll start scouting 24/7 for matches that fit your profile."
    ]


@base_router.register(
    command="help",
    description="Show help information",
)
async def help_command(message: types.Message):
    """Show available commands and bot information."""
    return [
        "Avasara at your service 🫡",
        "",
        "I'm dedicated to finding you the best opportunities, bounties, and grants while you focus on what matters.",
        "",
        "Available commands:",
        "/start - Connect your account",
        "/help - Show this help message",
        "",
        f"Manage your profile at: {config.FRONTEND_URL}"
    ]




