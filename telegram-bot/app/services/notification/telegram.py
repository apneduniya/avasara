import typing as t

from app.core.logging import logger
from app.type_defs.base import BackendAPIResponse

from app.services.core.notification import BaseNotificationService
from app.services.core.api import APIService
from app.services.notification.routes import TelegramAPIRoutes, UserAPIRoutes

from app.provider.bot_controller import get_bot_controller
from app.provider.bot import get_bot


class TelegramNotificationService(BaseNotificationService):
    """
    Telegram notification service for sending opportunity notifications to users.

    This service:
    - Retrieves user's chat_id from the backend (stored when user starts the bot)
    - Sends formatted opportunity notifications via Telegram
    - Temporarily pauses the bot controller to avoid conflicts during sending
    
    Note: Users must start the bot first (Telegram API limitation).
    The chat_id is stored in their profile when they use /start connect_telegram.
    """

    def __init__(self, username: str):
        """
        Initialize the Telegram notification service.

        Args:
            username: Telegram username to send notifications to
        """
        self._bot_controller = get_bot_controller()
        self._bot = get_bot()
        
        self.username: str = username
        self.chat_id: t.Optional[int] = None
        self.telegram_api: t.Optional[APIService[TelegramAPIRoutes]] = None
        self.user_api: t.Optional[APIService[UserAPIRoutes]] = None

    async def initialize(self) -> None:
        """
        Initialize the service by retrieving the user's chat_id.

        Steps:
        1. Stops bot controller to prevent message conflicts
        2. Fetches chat_id from backend (stored in user profile)
        3. Raises error if chat_id not found (user hasn't started bot)

        Raises:
            ValueError: If chat_id not found - user must start the bot first
        """
        await self._bot_controller.close()

        self.telegram_api = APIService[TelegramAPIRoutes](
            service_name="telegram",
            base_url=TelegramAPIRoutes.BASE  # pyright: ignore[reportArgumentType]
        )
        self.user_api = APIService[UserAPIRoutes](
            service_name="user",
            base_url=UserAPIRoutes.BASE  # pyright: ignore[reportArgumentType]
        )

        self.chat_id = await self._get_chat_id_from_backend(self.username)
        if self.chat_id is None:
            logger.error(
                f"Chat ID not found for username: {self.username}. "
                "User must start the bot first to receive notifications."
            )
            raise ValueError(
                f"Chat ID not found for username: {self.username}. "
                "User must start the bot on Telegram first. "
                "This is a Telegram API limitation."
            )

    async def send_notification(
        self,
        message: str,
        opportunity_id: t.Optional[int] = None,
        application_url: t.Optional[str] = None
    ) -> None:
        """
        Send an opportunity notification to the user.

        Args:
            message: Notification text (supports Markdown formatting)
            opportunity_id: Optional opportunity ID for feedback buttons
            application_url: Optional URL for the Apply Now button
        """
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

        # Create inline keyboard
        reply_markup = None
        keyboard_buttons = []

        # Primary action: Apply Now button (if URL available)
        if application_url:
            keyboard_buttons.append([
                InlineKeyboardButton(text="🚀 Apply Now", url=application_url)
            ])

        # Feedback buttons (if opportunity_id provided)
        if opportunity_id:
            feedback_row = [
                InlineKeyboardButton(text="👍 Helpful", callback_data=f"feedback:{opportunity_id}:helpful"),
                InlineKeyboardButton(text="👎 Not relevant", callback_data=f"feedback:{opportunity_id}:not_relevant"),
            ]
            keyboard_buttons.append(feedback_row)

        if keyboard_buttons:
            reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
        
        if self.chat_id is None:
            logger.error("Cannot send message - chat_id is None")
            raise ValueError("chat_id is None")
            
        await self._bot.send_message(
            chat_id=self.chat_id,
            text=message.replace('_', '\\_'),
            parse_mode="Markdown",
            reply_markup=reply_markup
        )
        logger.info(f"Sent notification to {self.username} (chat_id: {self.chat_id}, opportunity_id: {opportunity_id})")
    
    async def _get_chat_id_from_backend(self, username: str) -> t.Optional[int]:
        """
        Retrieve chat_id from backend API.
        
        The chat_id is stored in the user's profile when they start the bot
        with /start connect_telegram command.

        Args:
            username: Telegram username

        Returns:
            Chat ID if found, None otherwise
        """
        try:
            if self.user_api is None:
                logger.error("User API not initialized")
                return None
            response = self.user_api.get(
                UserAPIRoutes.GET_CHAT_ID_BY_USERNAME,
                params={"telegram_username": username}
            )
            chat_id = response.get("data")
            if chat_id:
                logger.debug(f"Retrieved chat_id {chat_id} for username {username}")
            return chat_id
        except Exception as e:
            logger.error(f"Error getting chat_id for {username}: {e}")
            return None
    
    async def end(self) -> None:
        """
        Called after sending notifications.
        
        Note: No need to restart polling - start_bot() task in main.py
        automatically restarts polling when stop_polling() returns.
        """
        logger.debug("Notification sent, bot controller will automatically resume polling")


if __name__ == "__main__":
    import asyncio
    
    async def main():
        notification_service = TelegramNotificationService(username="thatsmeadarsh")
        await notification_service.initialize()  # Initialize before use
        await notification_service.send_notification("Hello world! *bold* _italic_ [link](https://www.google.com)")
        logger.info("Notification sent!")

    asyncio.run(main())


