import typing as t
from app.core.logging import logger
from app.repository.users_profile import UsersProfileRepository


class TelegramIntegrationService:
    """
    Service for managing Telegram integration with user profiles.
    
    Handles Telegram-specific operations like storing chat_id and username
    when users connect their Telegram accounts.
    """
    
    def __init__(self):
        self.users_profile_repository = UsersProfileRepository()
        logger.debug("Initialized TelegramIntegrationService")
    
    async def get_chat_id_by_username(self, telegram_username: str) -> t.Optional[int]:
        """
        Get Telegram chat_id by username from user profile.
        
        Args:
            telegram_username: The Telegram username
            
        Returns:
            chat_id if found, None otherwise
        """
        try:
            user = await self.users_profile_repository.get_by_telegram_username(telegram_username)
            
            if user and user.opportunity_delivery_channel:
                channel = user.opportunity_delivery_channel
                if isinstance(channel, dict):
                    chat_id = channel.get("telegram_chat_id")
                    if chat_id:
                        logger.debug(f"Found chat_id {chat_id} for username {telegram_username}")
                        return chat_id
            
            logger.debug(f"No chat_id found for username {telegram_username}")
            return None
        except Exception as e:
            logger.error(f"Error getting chat_id for username {telegram_username}: {e}")
            return None
    
    async def update_chat_id_by_username(self, telegram_username: str, chat_id: int) -> bool:
        """
        Update Telegram chat_id for a user by their username.
        
        This is called when a user starts the Telegram bot, allowing us to
        store their chat_id for sending notifications.
        
        Args:
            telegram_username: The Telegram username
            chat_id: The Telegram chat_id to store
            
        Returns:
            True if successful, False otherwise
        """
        try:
            user = await self.users_profile_repository.get_by_telegram_username(telegram_username)
            
            if user is None:
                logger.warning(f"No user found with telegram_username: {telegram_username}")
                return False
            
            # Update the chat_id in opportunity_delivery_channel
            channel = user.opportunity_delivery_channel or {}
            if isinstance(channel, dict):
                channel["telegram_chat_id"] = chat_id
                user.opportunity_delivery_channel = channel
                await self.users_profile_repository.save(user)
                logger.info(f"Successfully updated chat_id {chat_id} for username: {telegram_username}")
                return True
            else:
                logger.error(f"Invalid delivery channel format for username: {telegram_username}")
                return False
                
        except Exception as e:
            logger.error(f"Error updating chat_id for username {telegram_username}: {e}")
            return False

