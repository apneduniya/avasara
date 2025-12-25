from typing import List

from fastapi import APIRouter, HTTPException, Query, Depends, BackgroundTasks
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.models.core.pageable import PageRequestSchema
from app.schemas.users_profile import UserProfileSchema, RequestUserOnboarding
from app.service.chat.data import ChatService
from app.service.opportunity.recompute import RecomputeForYouService
from app.types.base import BackendAPIResponse
from app.service.users.profile import UsersProfileService, UserProfileAlreadyExistsError, UserProfileNotFoundError
from app.utils.country_currency import get_currency_from_country


users_profile_router = APIRouter()


@cbv(users_profile_router)
class UsersProfileController:
    def __init__(self):
        self.chat_service = ChatService()
        self.pageable = PageRequestSchema(page=1, size=10, sort='created_at', direction='DESC')
        self.users_profile_service = UsersProfileService()
        self.recompute_service = RecomputeForYouService()

    @users_profile_router.get("/get-chat-id-by-username", response_model=BackendAPIResponse[int])
    async def get_chat_id_by_username(
        self,
        telegram_username: str = Query(..., description="Telegram username"),
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Get chat ID by username.
        
        Requires authentication. Users can only get chat IDs for their own username.
        This is used to verify Telegram username ownership.
        """
        logger.info(f"Fetching chat ID for telegram username: {telegram_username} by authenticated user: {authenticated_user_id}")
        
        if not telegram_username or not telegram_username.strip():
            logger.warning("Empty telegram username provided")
            raise HTTPException(status_code=400, detail="Telegram username cannot be empty")
        
        try:
            # Get chat id
            logger.debug(f"Calling chat service to get chat ID for username: {telegram_username}")
            chat_id = await self.chat_service.get_chat_id_by_username(telegram_username)
            
            if chat_id is None:
                logger.warning(f"No chat ID found for telegram username: {telegram_username}")
                raise HTTPException(status_code=404, detail="User not found")
            
            # Verify that the chat_id matches the authenticated user_id
            # In Telegram, for private chats, chat_id equals user_id
            chat_id_str = str(chat_id)
            if chat_id_str != authenticated_user_id:
                logger.warning(f"User {authenticated_user_id} attempted to get chat_id {chat_id} for username {telegram_username}")
                raise HTTPException(
                    status_code=403,
                    detail="You can only get chat IDs for your own username"
                )
            
            logger.info(f"Successfully retrieved chat ID {chat_id} for username: {telegram_username}")
            return BackendAPIResponse(
                success=True, 
                message="Chat ID fetched successfully", 
                data=chat_id
            )
        except HTTPException:
            # Re-raise HTTP exceptions without additional logging
            raise
        except Exception as e:
            logger.error(f"Unexpected error fetching chat ID for username {telegram_username}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))

    @users_profile_router.post('/onboarding', response_model=BackendAPIResponse, status_code=201)
    async def user_onboarding(
        self,
        background_tasks: BackgroundTasks,
        user_data: RequestUserOnboarding,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        User onboarding for the authenticated user.
        
        Requires authentication. Uses the authenticated user's ID, ignoring user_id in request body.
        After successful onboarding, triggers background recompute of personalized opportunities.
        """
        logger.info(f"Received user onboarding request from authenticated user: {authenticated_user_id}")
        
        # Use authenticated_user_id instead of user_data.user_id for security
        # Optionally validate that they match if user_id is provided in body
        if user_data.user_id and authenticated_user_id != user_data.user_id:
            logger.warning(f"User ID mismatch: authenticated={authenticated_user_id}, request={user_data.user_id}. Using authenticated user ID.")
        
        logger.debug(f"User data: {user_data}")
        
        try:
            # Set preferred_currency based on country (country is used for currency preference)
            preferred_currency = get_currency_from_country(user_data.country)
            
            data = UserProfileSchema(
                full_name=user_data.full_name,
                user_id=authenticated_user_id,  # Use authenticated user ID
                email=user_data.email,
                key_skills=user_data.key_skills,
                professional_status=user_data.professional_status,
                opportunity_delivery_channel=user_data.delivery_channel,
                invited_by_user_id=user_data.invited_by_user_id,  # Record who invited this user
                city=user_data.city,
                country=user_data.country,
                preferred_currency=preferred_currency
            )
            await self.users_profile_service.create_user_profile(data)
            
            # Trigger background recompute of personalized opportunities
            logger.info(f"Triggering background recompute for user {authenticated_user_id} after onboarding")
            background_tasks.add_task(
                self.recompute_service.recompute_for_user,
                authenticated_user_id
            )
            
            return BackendAPIResponse(success=True, message="User onboarding successful")
        except UserProfileAlreadyExistsError:
            logger.warning(f"User profile already exists for user_id: {authenticated_user_id}")
            raise HTTPException(status_code=400, detail="User profile already exists")
        except Exception as e:
            logger.error(f"Error onboarding user: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))

    @users_profile_router.get('/onboarding-status', response_model=BackendAPIResponse[bool], status_code=200)
    async def has_onboarding_completed(
        self, 
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Check if the authenticated user has completed onboarding.
        
        Requires authentication. Returns the onboarding status for the authenticated user.
        """
        logger.info(f"Checking onboarding status for authenticated user: {authenticated_user_id}")

        data = await self.users_profile_service.onboarding_status(authenticated_user_id)
        return BackendAPIResponse(success=True, message="User onboarding status retrieved", data=data)

    @users_profile_router.get('/profile', response_model=BackendAPIResponse[UserProfileSchema], status_code=200)
    async def get_user_profile(
        self, 
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Get the authenticated user's profile.
        
        Requires authentication. Returns the profile for the authenticated user.
        """
        logger.info(f"Getting user profile for authenticated user: {authenticated_user_id}")
        
        try:
            data = await self.users_profile_service.get_user_profile(authenticated_user_id)
            return BackendAPIResponse(success=True, message="User profile fetched successfully", data=data)
        except UserProfileNotFoundError:
            logger.warning(f"User profile not found for user_id: {authenticated_user_id}")
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error getting user profile: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @users_profile_router.get(
        '/invited-users',
        response_model=BackendAPIResponse[List[UserProfileSchema]],
        status_code=200
    )
    async def get_invited_users(
        self,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Get all users invited by the authenticated user.
        
        Requires authentication. Returns the list of users invited by the authenticated user.
        
        Useful for:
        - Campaign tracking (checking if user has invited X users for rewards)
        - Displaying referral list
        - Analytics
        """
        logger.info(f"Getting invited users for authenticated user: {authenticated_user_id}")
        
        try:
            invited_users = await self.users_profile_service.get_invited_users(authenticated_user_id)
            
            logger.info(f"Successfully retrieved {len(invited_users)} invited users for {authenticated_user_id}")
            return BackendAPIResponse[List[UserProfileSchema]](
                success=True,
                message=f"Found {len(invited_users)} invited users",
                data=invited_users
            )
        except Exception as e:
            logger.error(f"Error getting invited users for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Error retrieving invited users: {e}")
    
    @users_profile_router.get(
        '/invited-users/count',
        response_model=BackendAPIResponse[int],
        status_code=200
    )
    async def count_invited_users(
        self,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Count how many users the authenticated user has invited.
        
        Requires authentication. Returns the count of users invited by the authenticated user.
        
        Useful for:
        - Campaign rewards (e.g., "Invite 5 users to get free pro version")
        - Quick referral statistics
        - Progress tracking
        """
        logger.info(f"Counting invited users for authenticated user: {authenticated_user_id}")
        
        try:
            count = await self.users_profile_service.count_invited_users(authenticated_user_id)
            
            logger.info(f"User {authenticated_user_id} has invited {count} users")
            return BackendAPIResponse[int](
                success=True,
                message=f"User has invited {count} users",
                data=count
            )
        except Exception as e:
            logger.error(f"Error counting invited users for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Error counting invited users: {e}")
    
    @users_profile_router.put('/profile', response_model=BackendAPIResponse[UserProfileSchema], status_code=200)
    async def update_user_profile(
        self,
        background_tasks: BackgroundTasks,
        update_data: UserProfileSchema,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Update the authenticated user's profile.
        
        Requires authentication. Only updates fields provided in the request.
        If key_skills or preferred_currency change, triggers background recompute of personalized opportunities.
        """
        logger.info(f"Updating user profile for authenticated user: {authenticated_user_id}")
        
        try:
            # Get existing profile to compare changes
            existing_profile = await self.users_profile_service.get_user_profile(authenticated_user_id)
            
            # Ensure user_id matches authenticated user
            update_data.user_id = authenticated_user_id
            
            # Update profile
            updated_profile = await self.users_profile_service.update_user_profile(
                authenticated_user_id,
                update_data
            )
            
            # Check if key_skills or preferred_currency changed
            skills_changed = (
                update_data.key_skills is not None and
                set(update_data.key_skills) != set(existing_profile.key_skills)
            )
            currency_changed = (
                update_data.preferred_currency is not None and
                update_data.preferred_currency != existing_profile.preferred_currency
            )
            
            if skills_changed or currency_changed:
                logger.info(
                    f"Profile changes detected for user {authenticated_user_id}: "
                    f"skills_changed={skills_changed}, currency_changed={currency_changed}. "
                    f"Triggering background recompute"
                )
                background_tasks.add_task(
                    self.recompute_service.recompute_for_user,
                    authenticated_user_id
                )
            
            return BackendAPIResponse[UserProfileSchema](
                success=True,
                message="User profile updated successfully",
                data=updated_profile
            )
        except UserProfileNotFoundError:
            logger.warning(f"User profile not found for user_id: {authenticated_user_id}")
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error updating user profile for user {authenticated_user_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Error updating user profile: {e}")
