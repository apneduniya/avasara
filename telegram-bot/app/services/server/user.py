from app.services.core.api import APIService
from app.services.server.routes import UserAPIRoutes
from app.types.base import BackendAPIResponse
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
            base_url=UserAPIRoutes.BASE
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
            response: BackendAPIResponse[int] = self.api.get(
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
            request_data = {
                "telegram_username": telegram_username,
                "chat_id": chat_id
            }
            
            # Sign the request data
            signed_data, signature = sign_request_data(request_data)
            
            # Add signature to headers
            headers = {}
            if signature:
                headers["X-Bot-Signature"] = signature
            
            response: BackendAPIResponse = self.api.put(
                UserAPIRoutes.UPDATE_TELEGRAM_CHAT_ID,
                data=signed_data,
                headers=headers if headers else None
            )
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
        
        Args:
            telegram_username: The Telegram username
            notifications_paused: Whether to pause notifications (optional)
            notification_frequency: Frequency preference - 'realtime', 'daily', or 'weekly' (optional)
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # First, get the user's chat_id to find their user_id
            chat_id_response: BackendAPIResponse[int] = self.api.get(
                UserAPIRoutes.GET_CHAT_ID_BY_USERNAME,
                params={"telegram_username": telegram_username}
            )
            chat_id = chat_id_response.get("data")
            
            if chat_id is None:
                logger.warning(f"User {telegram_username} not found")
                return False
            
            # Build update data
            update_data = {}
            if notifications_paused is not None:
                update_data["notifications_paused"] = notifications_paused
            if notification_frequency is not None:
                update_data["notification_frequency"] = notification_frequency
            
            if not update_data:
                logger.warning("No preferences to update")
                return False
            
            # Sign the request data
            signed_data, signature = sign_request_data(update_data)
            
            # Add signature to headers
            headers = {}
            if signature:
                headers["X-Bot-Signature"] = signature
            
            # Call backend API
            # Note: This endpoint will need to be created in the backend
            # For now, we'll use a workaround by updating the profile
            # The backend endpoint should accept telegram_username and update preferences
            response: BackendAPIResponse = self.api.put(
                UserAPIRoutes.UPDATE_NOTIFICATION_PREFERENCES,
                data={**signed_data, "telegram_username": telegram_username},
                headers=headers if headers else None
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
            response: BackendAPIResponse = self.api.get(
                UserAPIRoutes.GET_NOTIFICATION_PREFERENCES,
                params={"telegram_username": telegram_username}
            )
            
            if response.get("success") and response.get("data"):
                return response.get("data")
            return None
        except Exception as e:
            logger.error(f"Error getting notification preferences for {telegram_username}: {e}")
            return None

