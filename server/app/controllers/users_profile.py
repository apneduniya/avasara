from fastapi import APIRouter, HTTPException, Query
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.models.core.pageable import PageRequestSchema
from app.schemas.users_profile import UserProfileSchema, RequestUserOnboarding
from app.service.chat.data import ChatService
from app.types.base import BackendAPIResponse
from app.service.users.profile import UsersProfileService, UserProfileAlreadyExistsError


users_profile_router = APIRouter()


@cbv(users_profile_router)
class UsersProfileController:
    def __init__(self):
        self.chat_service = ChatService()
        self.pageable = PageRequestSchema(page=1, size=10, sort='created_at', direction='DESC')
        self.users_profile_service = UsersProfileService()

    @users_profile_router.get("/get-chat-id-by-username", response_model=BackendAPIResponse[int])
    async def get_chat_id_by_username(self, telegram_username: str = Query(..., description="Telegram username")):
        """
        Get chat ID by username.
        """
        logger.info(f"Fetching chat ID for telegram username: {telegram_username}")
        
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
    async def user_onboarding(self, user_data: RequestUserOnboarding):
        """
        User onboarding
        """
        logger.info(f"Received user onboarding request for user_id: {user_data.email}")
        logger.debug(f"User data: {user_data}")
        
        try:
            data = UserProfileSchema(
                full_name=user_data.full_name,
                user_id=user_data.user_id,
                email=user_data.email,
                key_skills=user_data.key_skills,
                professional_status=user_data.professional_status,
                opportunity_delivery_channel=user_data.delivery_channel
            )
            await self.users_profile_service.create_user_profile(data)
            return BackendAPIResponse(success=True, message="User onboarding successful")
        except UserProfileAlreadyExistsError:
            raise HTTPException(status_code=400, detail="User profile already exists")
        except Exception as e:
            logger.error(f"Error onboarding user: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))