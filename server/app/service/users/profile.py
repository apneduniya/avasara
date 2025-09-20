from typing import List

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
                location="India",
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
