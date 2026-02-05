from app.services.core.api import APIService
from app.services.server.routes import UserAPIRoutes
from app.core.logging import logger
from app.core.bot_auth import sign_request_data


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
            base_url=UserAPIRoutes.BASE  # pyright: ignore[reportArgumentType]
        )
        logger.info("Initialized UserAPI")

    def check_user_connected(self, telegram_username: str) -> bool:
        """
        Check if a user is already connected (has a chat_id stored).
        
        Args:
            telegram_username: The Telegram username
            
        Returns:
            bool: True if user has a chat_id (is connected), False otherwise
        """
        if not telegram_username:
            return False
            
        try:
            response = self.api.get(
                UserAPIRoutes.GET_CHAT_ID_BY_USERNAME,
                params={"telegram_username": telegram_username}
            )
            chat_id = response.get("data")
            return chat_id is not None
        except Exception as e:
            # If endpoint returns 404, user is not connected
            # Other errors are logged but return False
            logger.debug(f"User {telegram_username} is not connected: {e}")
            return False

    def _make_signed_request(
        self, 
        method: str, 
        route: UserAPIRoutes, 
        data: dict, 
        params: dict | None = None
    ) -> dict:
        """
        Helper to make a signed request to the backend.
        """
        signed_data, signature = sign_request_data(data)
        headers = {"X-Bot-Signature": signature} if signature else {}
        
        if method.upper() == "PUT":
            return self.api.put(route, data=signed_data, params=params, headers=headers)
        elif method.upper() == "POST":
            return self.api.post(route, data=signed_data, params=params, headers=headers)
        else:
            raise ValueError(f"Unsupported signed method: {method}")

    def update_telegram_chat_id(self, telegram_username: str, chat_id: int) -> bool:
        """
        Update the Telegram chat_id for a user by their username.
        """
        try:
            request_data = {
                "telegram_username": telegram_username,
                "chat_id": chat_id
            }
            response = self._make_signed_request("PUT", UserAPIRoutes.UPDATE_TELEGRAM_CHAT_ID, request_data)
            return response.get("success", False)
        except Exception as e:
            logger.error(f"Error updating telegram chat_id for {telegram_username}: {e}")
            return False
    
    def update_notification_preferences(
        self,
        telegram_username: str,
        notifications_paused: bool | None = None,
        notification_frequency: str | None = None
    ) -> bool:
        """
        Update notification preferences for a user by their Telegram username.
        """
        # Build update data (body)
        update_data = {}
        if notifications_paused is not None:
            update_data["notifications_paused"] = notifications_paused
        if notification_frequency is not None:
            # Simple validation for frequency
            if notification_frequency not in ["realtime", "daily", "weekly"]:
                logger.warning(f"Invalid notification frequency: {notification_frequency}")
                return False
            update_data["notification_frequency"] = notification_frequency
        
        if not update_data:
            logger.warning("No preferences to update")
            return False

        try:
            response = self._make_signed_request(
                "PUT", 
                UserAPIRoutes.UPDATE_NOTIFICATION_PREFERENCES, 
                update_data,
                params={"telegram_username": telegram_username}
            )
            return response.get("success", False)
        except Exception as e:
            logger.error(f"Error updating notification preferences for {telegram_username}: {e}")
            return False
    
    def get_notification_preferences(self, telegram_username: str) -> dict | None:
        """
        Get notification preferences for a user by their Telegram username.
        
        Args:
            telegram_username: The Telegram username
            
        Returns:
            Dict with preferences (notifications_paused, notification_frequency) or None if not found
        """
        try:
            response = self.api.get(
                UserAPIRoutes.GET_NOTIFICATION_PREFERENCES,
                params={"telegram_username": telegram_username}
            )
            
            if response.get("success") and response.get("data"):
                return response.get("data")  # type: ignore
            return None
        except Exception as e:
            logger.error(f"Error getting notification preferences for {telegram_username}: {e}")
            return None

