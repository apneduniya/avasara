from typing import List

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.models.core.pageable import PageRequestSchema
from app.schemas.users_profile import UserProfileSchema, RequestUserOnboarding
from app.service.chat.data import ChatService
from app.types.base import BackendAPIResponse
from app.service.users.profile import UsersProfileService, UserProfileAlreadyExistsError, UserProfileNotFoundError


users_profile_router = APIRouter()


@cbv(users_profile_router)
class UsersProfileController:
    def __init__(self):
        self.chat_service = ChatService()
        self.pageable = PageRequestSchema(page=1, size=10, sort='created_at', direction='DESC')
        self.users_profile_service = UsersProfileService()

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
        user_data: RequestUserOnboarding,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        User onboarding
        
        Requires authentication. The authenticated user must match the user_id in the request.
        """
        logger.info(f"Received user onboarding request for user_id: {user_data.user_id} from authenticated user: {authenticated_user_id}")
        
        # Verify that the authenticated user matches the user_id in the request
        if authenticated_user_id != user_data.user_id:
            logger.warning(f"User ID mismatch: authenticated={authenticated_user_id}, request={user_data.user_id}")
            raise HTTPException(
                status_code=403, 
                detail="You can only create a profile for yourself"
            )
        
        logger.debug(f"User data: {user_data}")
        
        try:
            data = UserProfileSchema(
                full_name=user_data.full_name,
                user_id=user_data.user_id,
                email=user_data.email,
                key_skills=user_data.key_skills,
                professional_status=user_data.professional_status,
                opportunity_delivery_channel=user_data.delivery_channel,
                invited_by_user_id=user_data.invited_by_user_id  # Record who invited this user
            )
            await self.users_profile_service.create_user_profile(data)
            return BackendAPIResponse(success=True, message="User onboarding successful")
        except UserProfileAlreadyExistsError:
            logger.warning(f"User profile already exists for user_id: {user_data.user_id}")
            raise HTTPException(status_code=400, detail="User profile already exists")
        except Exception as e:
            logger.error(f"Error onboarding user: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))

    @users_profile_router.get('/onboarding-status', response_model=BackendAPIResponse[bool], status_code=200)
    async def has_onboarding_completed(
        self, 
        user_id: str = Query(..., description="User ID"),
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Check if the user has completed onboarding.
        
        Requires authentication. Users can only check their own onboarding status.
        """
        logger.info(f"Checking if user has completed onboarding for user_id: {user_id} from authenticated user: {authenticated_user_id}")
        
        # Verify that the authenticated user matches the requested user_id
        if authenticated_user_id != user_id:
            logger.warning(f"User ID mismatch: authenticated={authenticated_user_id}, request={user_id}")
            raise HTTPException(
                status_code=403,
                detail="You can only check your own onboarding status"
            )

        data = await self.users_profile_service.onboarding_status(user_id)
        return BackendAPIResponse(success=True, message="User onboarding completed", data=data)

    @users_profile_router.get('/profile', response_model=BackendAPIResponse[UserProfileSchema], status_code=200)
    async def get_user_profile(
        self, 
        user_id: str = Query(..., description="User ID"),
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Get user profile.
        
        Requires authentication. Users can only access their own profile.
        """
        logger.info(f"Getting user profile for user_id: {user_id} from authenticated user: {authenticated_user_id}")
        
        # Verify that the authenticated user matches the requested user_id
        if authenticated_user_id != user_id:
            logger.warning(f"User ID mismatch: authenticated={authenticated_user_id}, request={user_id}")
            raise HTTPException(
                status_code=403,
                detail="You can only access your own profile"
            )
        
        try:
            data = await self.users_profile_service.get_user_profile(user_id)
            return BackendAPIResponse(success=True, message="User profile fetched successfully", data=data)
        except UserProfileNotFoundError:
            logger.warning(f"User profile not found for user_id: {user_id}")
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
        inviter_user_id: str = Query(..., description="User ID of the person who invited others"),
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Get all users invited by a specific user.
        
        Requires authentication. Users can only see their own invited users.
        
        Useful for:
        - Campaign tracking (checking if user has invited X users for rewards)
        - Displaying referral list
        - Analytics
        """
        logger.info(f"Getting invited users for inviter: {inviter_user_id} from authenticated user: {authenticated_user_id}")
        
        # Verify that the authenticated user matches the inviter_user_id
        if authenticated_user_id != inviter_user_id:
            logger.warning(f"User ID mismatch: authenticated={authenticated_user_id}, request={inviter_user_id}")
            raise HTTPException(
                status_code=403,
                detail="You can only view your own invited users"
            )
        
        if not inviter_user_id or not inviter_user_id.strip():
            logger.warning("Empty inviter_user_id provided")
            raise HTTPException(status_code=400, detail="Inviter user ID cannot be empty")
        
        try:
            invited_users = await self.users_profile_service.get_invited_users(inviter_user_id)
            
            logger.info(f"Successfully retrieved {len(invited_users)} invited users for {inviter_user_id}")
            return BackendAPIResponse[List[UserProfileSchema]](
                success=True,
                message=f"Found {len(invited_users)} invited users",
                data=invited_users
            )
        except Exception as e:
            logger.error(f"Error getting invited users for inviter {inviter_user_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Error retrieving invited users: {e}")
    
    @users_profile_router.get(
        '/invited-users/count',
        response_model=BackendAPIResponse[int],
        status_code=200
    )
    async def count_invited_users(
        self,
        inviter_user_id: str = Query(..., description="User ID of the person who invited others"),
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Count how many users a specific user has invited.
        
        Requires authentication. Users can only count their own invited users.
        
        Useful for:
        - Campaign rewards (e.g., "Invite 5 users to get free pro version")
        - Quick referral statistics
        - Progress tracking
        """
        logger.info(f"Counting invited users for inviter: {inviter_user_id} from authenticated user: {authenticated_user_id}")
        
        # Verify that the authenticated user matches the inviter_user_id
        if authenticated_user_id != inviter_user_id:
            logger.warning(f"User ID mismatch: authenticated={authenticated_user_id}, request={inviter_user_id}")
            raise HTTPException(
                status_code=403,
                detail="You can only count your own invited users"
            )
        
        if not inviter_user_id or not inviter_user_id.strip():
            logger.warning("Empty inviter_user_id provided")
            raise HTTPException(status_code=400, detail="Inviter user ID cannot be empty")
        
        try:
            count = await self.users_profile_service.count_invited_users(inviter_user_id)
            
            logger.info(f"User {inviter_user_id} has invited {count} users")
            return BackendAPIResponse[int](
                success=True,
                message=f"User has invited {count} users",
                data=count
            )
        except Exception as e:
            logger.error(f"Error counting invited users for inviter {inviter_user_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Error counting invited users: {e}")
