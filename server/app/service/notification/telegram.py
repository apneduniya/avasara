import typing as t
import asyncio

from app.core.logging import logger

from app.service.core.api import APIService
from app.service.core.notification import BaseNotificationService
from app.service.notification.routes import TelegramAPIRoutes
from app.service.integration.telegram import TelegramIntegrationService


class TelegramNotificationService(BaseNotificationService):
    """
    Telegram notification service
    
    This service sends notifications to users via Telegram.
    It requires the user to have started the bot first (Telegram limitation).
    The chat_id is stored in the user profile when the user starts the bot.
    """

    def __init__(self, username: str):
        self.username = username
        self.api = APIService[TelegramAPIRoutes](
            service_name="telegram",
            base_url=TelegramAPIRoutes.BASE
        )
        self.telegram_integration_service = TelegramIntegrationService()
        
        self.chat_id = self._get_chat_id_from_service(username)
        if self.chat_id is None:
            logger.error(f"Chat ID not found for username: {username}. User must start the bot first.")
            raise ValueError(
                f"Chat ID not found for username: {username}. "
                "The user must start the bot on Telegram first. "
                "This is a Telegram API limitation - bots can only message users who have started the bot."
            )

    def send_notification(self, message: str) -> None:
        """Send a notification message to the user via Telegram"""
        self.api.post(TelegramAPIRoutes.SEND_MESSAGE, data={"chat_id": self.chat_id, "text": message, "parse_mode": "Markdown"})
        logger.info(f"Sent notification to {self.username} (chat_id: {self.chat_id})")

    def get_updates(self) -> t.List[t.Dict]:
        """Get updates from Telegram bot (for debugging)"""
        return self.api.get(TelegramAPIRoutes.GET_UPDATES)

    def get_me(self) -> t.Dict:
        """Get bot information"""
        return self.api.get(TelegramAPIRoutes.GET_ME)
    
    def _get_chat_id_from_service(self, username: str) -> t.Optional[int]:
        """
        Get chat_id using the Telegram integration service.
        
        Uses proper service layer instead of direct database access.
        """
        try:
            # Run async service method in sync context
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            chat_id = loop.run_until_complete(
                self.telegram_integration_service.get_chat_id_by_username(username)
            )
            return chat_id
        except Exception as e:
            logger.error(f"Error getting chat_id for {username}: {e}")
            return None
    


if __name__ == "__main__":
    def main():
        notification_service = TelegramNotificationService(username="thatsmeadarsh")
        notification_service.send_notification("Hello world! *bold* _italic_ [link](https://www.google.com)")

    main()


