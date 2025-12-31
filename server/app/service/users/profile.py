from typing import List, Optional

from fastapi import HTTPException

from app.core.logging import logger
from app.schemas.users_profile import UserProfileSchema, DevelopersProfile, OpportunityDeliveryChannel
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
    
    async def get_users_by_skill(self, skill: str) -> List[UserProfileSchema]:
        """
        Get users by skill.
        """
        # TODO: Implement this using database
        return [
            UserProfileSchema(
                user_id="demo_user_001",  # Added required user_id field
                full_name="Adarsh Gupta",
                email="thatsmeadarshgupta@gmail.com",
                city="Mumbai",
                country="India",
                professional_status="freelancer",
                years_of_experience=3,
                key_skills=[skill],
                language="English",
                linkedin_url="https://linkedin.com/in/thatsmeadarsh",
                twitter_url="https://twitter.com/thatsmeadarshgupta",
                portfolio_link="https://alice.dev",
                additional_information=DevelopersProfile(
                    github_url="https://github.com/thatsmeadarsh"
                ),
                opportunity_delivery_channel=OpportunityDeliveryChannel(
                    is_telegram=True,
                    telegram_username="thatsmeadarshgupta"
                ),
                status="active"
            )
        ]

    async def create_user_profile(self, user_data: UserProfileSchema):
        """
        Create a user profile.
        """
        try:
            user_profile = await self.onboarding_status(user_data.user_id)
            if user_profile:
                logger.warning(f"User profile already exists for user_id: {user_data.user_id}")
                raise UserProfileAlreadyExistsError()

            await self.users_profile_repository.save(user_data.to_orm())
        except Exception as e:
            logger.error(f"Error creating user profile: {e}", exc_info=True)
            raise

    async def onboarding_status(self, user_id: str) -> bool:
        """
        Check if the user has completed onboarding.
        """
        user_profile = await self.users_profile_repository.get_by_user_id(user_id)
        if user_profile:
            return True
        return False

    async def get_user_profile(self, user_id: str) -> UserProfileSchema:
        """
        Get user profile.
        """
        try:
            user_profile = await self.users_profile_repository.get_by_user_id(user_id)
            if not user_profile:
                logger.warning(f"User profile not found for user_id: {user_id}")
                raise UserProfileNotFoundError()

            user_profile_schema = UserProfileSchema.from_orm_entity(user_profile)
            user_profile_schema.onboarding_status = True

            return user_profile_schema
        except Exception as e:
            logger.error(f"Error getting user profile: {e}", exc_info=True)
            raise
    
    async def get_invited_users(self, inviter_user_id: str) -> List[UserProfileSchema]:
        """
        Get all users invited by a specific user.
        
        Args:
            inviter_user_id (str): The user_id of the person who invited others
            
        Returns:
            List[UserProfileSchema]: List of user profiles invited by this user
        """
        logger.info(f"Getting invited users for inviter: {inviter_user_id}")
        
        try:
            invited_users_orm = await self.users_profile_repository.get_invited_users(inviter_user_id)
            
            invited_users = []
            for orm in invited_users_orm:
                schema = UserProfileSchema.from_orm_entity(orm)
                schema.onboarding_status = True
                invited_users.append(schema)
            
            logger.info(f"Found {len(invited_users)} users invited by {inviter_user_id}")
            return invited_users
        except Exception as e:
            logger.error(f"Error getting invited users for inviter {inviter_user_id}: {e}", exc_info=True)
            raise
    
    async def count_invited_users(self, inviter_user_id: str) -> int:
        """
        Count how many users a specific user has invited.
        
        Args:
            inviter_user_id (str): The user_id of the person who invited others
            
        Returns:
            int: Number of users invited by this user
        """
        logger.info(f"Counting invited users for inviter: {inviter_user_id}")
        
        try:
            count = await self.users_profile_repository.count_invited_users(inviter_user_id)
            logger.info(f"User {inviter_user_id} has invited {count} users")
            return count
        except Exception as e:
            logger.error(f"Error counting invited users for inviter {inviter_user_id}: {e}", exc_info=True)
            raise
    
    async def update_user_profile(
        self,
        user_id: str,
        update_data: UserProfileSchema
    ) -> UserProfileSchema:
        """
        Update user profile.
        
        Args:
            user_id: User ID
            update_data: UserProfileSchema with fields to update
            
        Returns:
            Updated UserProfileSchema
        """
        logger.info(f"Updating user profile for user_id: {user_id}")
        
        try:
            # Get existing profile
            existing_profile = await self.users_profile_repository.get_by_user_id(user_id)
            if not existing_profile:
                raise UserProfileNotFoundError()
            
            # Convert the full update_data to ORM format using to_orm()
            # This ensures proper conversions (e.g., list to CSV for key_skills, dict for JSON fields)
            updated_orm = update_data.to_orm()
            
            # Update only the fields that were provided in update_data
            # Exclude system fields that shouldn't be manually updated
            update_dict = update_data.model_dump(exclude_unset=True, exclude={'user_id', 'id', 'created_at', 'updated_at', 'onboarding_status'})
            
            # Fields to skip when copying from ORM (system-managed fields)
            skip_fields = {'id', 'created_at', 'updated_at', 'user_id'}
            
            for key in update_dict.keys():
                # Skip system-managed fields
                if key in skip_fields:
                    continue
                    
                # Get the converted value from the ORM object
                if hasattr(updated_orm, key):
                    value = getattr(updated_orm, key)
                    setattr(existing_profile, key, value)
            
            # Save updated profile
            await self.users_profile_repository.save(existing_profile)
            
            # Return updated schema
            updated_schema = UserProfileSchema.from_orm_entity(existing_profile)
            updated_schema.onboarding_status = True
            
            logger.info(f"Successfully updated user profile for user_id: {user_id}")
            return updated_schema
            
        except UserProfileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error updating user profile for user_id {user_id}: {e}", exc_info=True)
            raise

    async def get_chat_id_by_telegram_username(self, telegram_username: str) -> Optional[int]:
        """
        Get chat_id by Telegram username.
        """
        try:
            chat_id = await self.users_profile_repository.get_chat_id_by_telegram_username(telegram_username)
            return chat_id
        except UserProfileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error getting chat_id by Telegram username {telegram_username}: {e}", exc_info=True)
            raise

    async def update_chat_id_by_telegram_username(self, telegram_username: str, chat_id: int) -> bool:
        """
        Update chat_id by Telegram username.
        """
        try:
            return await self.users_profile_repository.update_chat_id_by_username(telegram_username, chat_id)
        except Exception as e:
            logger.error(f"Error updating chat_id by Telegram username {telegram_username}: {e}", exc_info=True)
            raise
    
    async def get_user_profile_by_telegram_username(self, telegram_username: str) -> UserProfileSchema | None:
        """
        Get user profile by Telegram username.
        
        Args:
            telegram_username: The Telegram username
            
        Returns:
            UserProfileSchema if found, None otherwise
        """
        try:
            user_profile_orm = await self.users_profile_repository.get_by_telegram_username(telegram_username)
            if not user_profile_orm:
                return None
            
            user_profile_schema = UserProfileSchema.from_orm_entity(user_profile_orm)
            user_profile_schema.onboarding_status = True
            return user_profile_schema
        except Exception as e:
            logger.error(f"Error getting user profile by Telegram username {telegram_username}: {e}", exc_info=True)
            raise