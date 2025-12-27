from app.services.core.api import APIService
from app.services.server.routes import UserAPIRoutes
from app.types.base import BackendAPIResponse
from app.core.logging import logger


class UserService:
    """
    Service for interacting with the user API.
    """

    def __init__(self):
        """
        Initialize the user API client.
        """
        self.api = APIService[UserAPIRoutes](
            service_name="User API",
            base_url=UserAPIRoutes.BASE
        )
        logger.info("Initialized UserAPI")

    def update_telegram_chat_id(self, telegram_username: str, chat_id: int) -> bool:
        """
        Update the Telegram chat_id for a user by their username.
        
        Args:
            telegram_username: The Telegram username
            chat_id: The Telegram chat_id to store
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            response: BackendAPIResponse = self.api.put(
                UserAPIRoutes.UPDATE_TELEGRAM_CHAT_ID,
                data={
                    "telegram_username": telegram_username,
                    "chat_id": chat_id
                }
            )
            return response.get("success", False)
        except Exception as e:
            logger.error(f"Error updating telegram chat_id for {telegram_username}: {e}")
            return False

