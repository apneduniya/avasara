from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from shared.schemas.users_profile import UserProfileSchema
from app.repository.users_profile import UsersProfileRepository


class UserProfileAlreadyExistsError(Exception):
    """Raised when attempting to create a user profile that already exists."""
    pass


class UserProfileNotFoundError(Exception):
    """Raised when attempting to get a user profile that does not exist."""
    pass


class UsersProfileService:
    """
    Service for managing users data.
    """
    
    def __init__(self):
        self.users_profile_repository = UsersProfileRepository()
    
    async def get_users_by_skill(self, skill: str, session: AsyncSession | None = None) -> List[UserProfileSchema]:
        """Get users by skill."""
        try:
            users_orm = await self.users_profile_repository.get_users_by_skill(skill, session=session)
            return list(users_orm)
        except Exception as e:
            logger.error(f"Error getting users by skill {skill}: {e}", exc_info=True)
            raise

    async def create_user_profile(self, user_data: UserProfileSchema, session: AsyncSession | None = None):
        """Create a user profile."""
        try:
            user_profile = await self.onboarding_status(user_data.user_id, session=session)
            if user_profile:
                logger.warning(f"User profile already exists for user_id: {user_data.user_id}")
                raise UserProfileAlreadyExistsError()

            await self.users_profile_repository.save(user_data.to_orm(), session=session)
        except Exception as e:
            logger.error(f"Error creating user profile: {e}", exc_info=True)
            raise

    async def onboarding_status(self, user_id: str, session: AsyncSession | None = None) -> bool:
        """Check if the user has completed onboarding."""
        user_profile = await self.users_profile_repository.get_by_user_id(user_id, session=session)
        return user_profile is not None

    async def get_user_profile(self, user_id: str, session: AsyncSession | None = None) -> UserProfileSchema:
        """Get user profile."""
        try:
            user_profile = await self.users_profile_repository.get_by_user_id(user_id, session=session)
            if not user_profile:
                logger.warning(f"User profile not found for user_id: {user_id}")
                raise UserProfileNotFoundError()

            user_profile_schema = UserProfileSchema.from_orm_entity(user_profile)
            user_profile_schema.onboarding_status = True
            return user_profile_schema
        except Exception as e:
            logger.error(f"Error getting user profile: {e}", exc_info=True)
            raise
    
    async def get_invited_users(self, inviter_user_id: str, session: AsyncSession | None = None) -> List[UserProfileSchema]:
        """Get all users invited by a specific user."""
        try:
            invited_users_orm = await self.users_profile_repository.get_invited_users(inviter_user_id, session=session)
            invited_users = []
            for orm in invited_users_orm:
                schema = UserProfileSchema.from_orm_entity(orm)
                schema.onboarding_status = True
                invited_users.append(schema)
            return invited_users
        except Exception as e:
            logger.error(f"Error getting invited users for inviter {inviter_user_id}: {e}", exc_info=True)
            raise
    
    async def count_invited_users(self, inviter_user_id: str, session: AsyncSession | None = None) -> int:
        """Count how many users a specific user has invited."""
        try:
            return await self.users_profile_repository.count_invited_users(inviter_user_id, session=session)
        except Exception as e:
            logger.error(f"Error counting invited users for inviter {inviter_user_id}: {e}", exc_info=True)
            raise
    
    async def update_user_profile(
        self,
        user_id: str,
        update_data: UserProfileSchema,
        session: AsyncSession | None = None
    ) -> UserProfileSchema:
        """Update user profile."""
        try:
            # Get existing profile within the same session
            existing_profile = await self.users_profile_repository.get_by_user_id(user_id, session=session)
            if not existing_profile:
                raise UserProfileNotFoundError()
            
            updated_orm = update_data.to_orm()
            update_dict = update_data.model_dump(exclude_unset=True, exclude={'user_id', 'id', 'created_at', 'updated_at', 'onboarding_status'})
            skip_fields = {'id', 'created_at', 'updated_at', 'user_id'}
            
            for key in update_dict.keys():
                if key in skip_fields:
                    continue
                if hasattr(updated_orm, key):
                    setattr(existing_profile, key, getattr(updated_orm, key))
            
            # Save using the shared session
            await self.users_profile_repository.save(existing_profile, session=session)
            
            updated_schema = UserProfileSchema.from_orm_entity(existing_profile)
            updated_schema.onboarding_status = True
            return updated_schema
        except UserProfileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error updating user profile for user_id {user_id}: {e}", exc_info=True)
            raise

    async def get_chat_id_by_telegram_username(self, telegram_username: str, session: AsyncSession | None = None) -> int | None:
        """Get chat_id by Telegram username."""
        try:
            chat_id = await self.users_profile_repository.get_chat_id_by_telegram_username(telegram_username, session=session)
            if not chat_id:
                raise UserProfileNotFoundError(f"Chat ID not found for Telegram username: {telegram_username}")
            return chat_id
        except Exception as e:
            logger.error(f"Error getting chat_id by Telegram username {telegram_username}: {e}", exc_info=True)
            raise

    async def update_chat_id_by_telegram_username(self, telegram_username: str, chat_id: int, session: AsyncSession | None = None) -> bool:
        """Update chat_id by Telegram username."""
        try:
            return await self.users_profile_repository.update_chat_id_by_username(telegram_username, chat_id, session=session)
        except Exception as e:
            logger.error(f"Error updating chat_id by Telegram username {telegram_username}: {e}", exc_info=True)
            raise
    
    async def get_user_profile_by_telegram_username(self, telegram_username: str, session: AsyncSession | None = None) -> UserProfileSchema:
        """Get user profile by Telegram username."""
        try:
            user_profile_orm = await self.users_profile_repository.get_by_telegram_username(telegram_username, session=session)
            if not user_profile_orm:
                raise UserProfileNotFoundError(f"User profile not found for Telegram username: {telegram_username}")
            
            user_profile_schema = UserProfileSchema.from_orm_entity(user_profile_orm)
            user_profile_schema.onboarding_status = True
            return user_profile_schema
        except Exception as e:
            logger.error(f"Error getting user profile by Telegram username {telegram_username}: {e}", exc_info=True)
            raise
