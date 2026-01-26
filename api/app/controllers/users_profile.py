from typing import Any, Literal, cast
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter, HTTPException, Query, Depends, BackgroundTasks, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.core.bot_auth import verify_bot_signature
from shared.models.core.pageable import PageRequestSchema
from shared.schemas.users_profile import UserProfileSchema, RequestUserOnboarding, PartialUserProfileUpdate, UpdateTelegramChatIdRequest
from pydantic import BaseModel
from app.type_defs.base import BackendAPIResponse
from app.service.users.profile import UsersProfileService, UserProfileAlreadyExistsError, UserProfileNotFoundError
from app.utils.country_currency import get_currency_from_country
from app.core.rate_limit import critical_rate_limit, authenticated_rate_limit, public_rate_limit
from app.core.metrics import (
    track_user_onboarding,
    track_user_profile_update
)
from infra.config import config
from infra.postgres import get_db


class UpdateNotificationPreferencesRequest(BaseModel):
    """Request schema for updating notification preferences."""
    telegram_username: str
    notifications_paused: bool | None = None
    notification_frequency: str | None = None  # realtime/daily/weekly


class NotificationPreferencesResponse(BaseModel):
    """Response schema for notification preferences."""
    notifications_paused: bool
    notification_frequency: str


users_profile_router = APIRouter()


@cbv(users_profile_router)
class UsersProfileController:
    def __init__(self):
        self.pageable = PageRequestSchema(page=1, size=10, sort='created_at', direction='DESC')
        self.users_profile_service = UsersProfileService()

    @users_profile_router.get("/get-chat-id-by-username", response_model=BackendAPIResponse[int])
    # @critical_rate_limit(requests=10, period=60)  # Bot endpoint - limit to 10/min
    async def get_chat_id_by_username(
        self,
        request: Request,
        response: Response,
        telegram_username: str | None = Query(None, description="Telegram username"),
        user_id: str | None = Query(None, description="User ID"),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get chat_id by Telegram username or User ID.
        """
        if user_id:
            logger.info(f"Fetching chat_id for user_id: {user_id}")
            try:
                chat_id = await self.users_profile_service.get_chat_id_by_user_id(user_id, session=db)
                return BackendAPIResponse(success=True, message="Chat ID fetched successfully", data=chat_id)
            except UserProfileNotFoundError:
                raise HTTPException(status_code=404, detail="Chat ID not found for this user.")

        logger.info(f"Fetching chat_id for telegram username: {telegram_username}")
        
        if not telegram_username or not telegram_username.strip():
            logger.warning("Neither user_id nor telegram username provided")
            raise HTTPException(status_code=400, detail="Either user_id or telegram_username must be provided")
        
        try:
            chat_id = await self.users_profile_service.get_chat_id_by_telegram_username(telegram_username, session=db)
            
            logger.info(f"Successfully retrieved chat_id {chat_id} for username: {telegram_username}")
            return BackendAPIResponse(
                success=True,
                message="Chat ID fetched successfully",
                data=chat_id
            )
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="Chat ID not found. User may not have started the bot yet.")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error fetching chat_id for username {telegram_username}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))

    @users_profile_router.post('/onboarding', response_model=BackendAPIResponse, status_code=201)
    @authenticated_rate_limit(requests=5, period=60)  # Critical: onboarding should be limited
    async def user_onboarding(
        self,
        user_data: RequestUserOnboarding,
        request: Request,
        response: Response,
        background_tasks: BackgroundTasks,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        User onboarding for the authenticated user.
        """
        logger.info(f"Received user onboarding request from authenticated user: {authenticated_user_id}")
        
        try:
            # Set preferred_currency based on country
            preferred_currency = get_currency_from_country(user_data.country)
            
            data = UserProfileSchema(
                full_name=user_data.full_name,
                user_id=authenticated_user_id,
                email=user_data.email,
                key_skills=user_data.key_skills,
                professional_status=user_data.professional_status,
                opportunity_delivery_channel=user_data.delivery_channel,
                invited_by_user_id=user_data.invited_by_user_id,
                city=user_data.city,
                country=user_data.country,
                preferred_currency=preferred_currency
            )
            await self.users_profile_service.create_user_profile(data, background_tasks, session=db)
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_user_onboarding("success")
            
            return BackendAPIResponse(success=True, message="User onboarding successful")
        except UserProfileAlreadyExistsError:
            if config.METRICS_ENABLED:
                track_user_onboarding("already_exists")
            raise HTTPException(status_code=400, detail="User profile already exists")
        except Exception as e:
            logger.error(f"Error onboarding user: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))

    @users_profile_router.get('/onboarding-status', response_model=BackendAPIResponse[bool], status_code=200)
    @authenticated_rate_limit(requests=30, period=60)
    async def has_onboarding_completed(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """Check if authenticated user completed onboarding."""
        data = await self.users_profile_service.onboarding_status(authenticated_user_id, session=db)
        return BackendAPIResponse(success=True, message="User onboarding status retrieved", data=data)

    @users_profile_router.get('/profile', response_model=BackendAPIResponse[UserProfileSchema], status_code=200)
    @authenticated_rate_limit(requests=60, period=60)
    async def get_user_profile(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """Get authenticated user's profile."""
        try:
            data = await self.users_profile_service.get_user_profile(authenticated_user_id, session=db)
            return BackendAPIResponse(success=True, message="User profile fetched successfully", data=data)
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error getting user profile: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @users_profile_router.get('/invited-users', response_model=BackendAPIResponse[list[UserProfileSchema]], status_code=200)
    @authenticated_rate_limit(requests=30, period=60)
    async def get_invited_users(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """Get all users invited by the authenticated user."""
        try:
            invited_users = await self.users_profile_service.get_invited_users(authenticated_user_id, session=db)
            return BackendAPIResponse[list[UserProfileSchema]](
                success=True,
                message=f"Found {len(invited_users)} invited users",
                data=invited_users
            )
        except Exception as e:
            logger.error(f"Error getting invited users: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @users_profile_router.get('/invited-users/count', response_model=BackendAPIResponse[int], status_code=200)
    @authenticated_rate_limit(requests=60, period=60)
    async def count_invited_users(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """Count how many users the authenticated user has invited."""
        try:
            count = await self.users_profile_service.count_invited_users(authenticated_user_id, session=db)
            return BackendAPIResponse[int](
                success=True,
                message=f"User has invited {count} users",
                data=count
            )
        except Exception as e:
            logger.error(f"Error counting invited users: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @users_profile_router.put('/profile', response_model=BackendAPIResponse[UserProfileSchema], status_code=200)
    @authenticated_rate_limit(requests=20, period=60)
    async def update_user_profile(
        self,
        update_data: PartialUserProfileUpdate,
        request: Request,
        response: Response,
        background_tasks: BackgroundTasks,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """Update authenticated user's profile."""
        try:
            updated_profile = await self.users_profile_service.update_user_profile_with_changes(
                user_id=authenticated_user_id,
                update_data=update_data,
                background_tasks=background_tasks,
                session=db
            )
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_user_profile_update("partial")
            
            return BackendAPIResponse[UserProfileSchema](
                success=True, 
                message="User profile updated successfully", 
                data=updated_profile
            )
            
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error updating user profile: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @users_profile_router.put("/update-telegram-chat-id", response_model=BackendAPIResponse, status_code=200)
    @critical_rate_limit(requests=5, period=60)
    async def update_telegram_chat_id(
        self,
        update_telegram_chat_id_request: UpdateTelegramChatIdRequest,
        request: Request,
        response: Response,
        db: AsyncSession = Depends(get_db),
        _: Any = Depends(verify_bot_signature),
    ):
        """Update Telegram chat_id for a user."""
        update_request = update_telegram_chat_id_request
        try:
            success = await self.users_profile_service.update_chat_id_by_telegram_username(
                update_request.telegram_username, 
                update_request.chat_id,
                session=db
            )
            if not success:
                raise HTTPException(status_code=404, detail="User not found")
            return BackendAPIResponse(success=True, message="Telegram chat_id updated successfully")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error updating telegram chat_id: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @users_profile_router.put("/preferences/notifications", response_model=BackendAPIResponse, status_code=200)
    @critical_rate_limit(requests=10, period=60)
    async def update_notification_preferences(
        self,
        update_request: UpdateNotificationPreferencesRequest,
        request: Request,
        response: Response,
        db: AsyncSession = Depends(get_db),
        _: Any = Depends(verify_bot_signature),
    ):
        """Update notification preferences for a user."""
        try:
            await self.users_profile_service.update_notification_preferences_by_username(
                telegram_username=update_request.telegram_username,
                notifications_paused=update_request.notifications_paused,
                notification_frequency=update_request.notification_frequency,
                session=db
            )
            
            return BackendAPIResponse(
                success=True, 
                message="Notification preferences updated successfully"
            )
            
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error updating notification preferences: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @users_profile_router.get("/preferences/notifications", response_model=BackendAPIResponse[NotificationPreferencesResponse], status_code=200)
    # @critical_rate_limit(requests=10, period=60)
    async def get_notification_preferences(
        self,
        request: Request,
        response: Response,
        telegram_username: str | None = Query(None, description="Telegram username"),
        user_id: str | None = Query(None, description="User ID"),
        db: AsyncSession = Depends(get_db)
    ):
        """Get notification preferences for a user."""
        try:
            if user_id:
                user_profile = await self.users_profile_service.get_user_profile(user_id, session=db)
            elif telegram_username:
                user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(telegram_username, session=db)
            else:
                raise HTTPException(status_code=400, detail="Either user_id or telegram_username must be provided")
            
            preferences = NotificationPreferencesResponse(
                notifications_paused=user_profile.notifications_paused or False,
                notification_frequency=user_profile.notification_frequency or "realtime"
            )
            return BackendAPIResponse(success=True, message="Notification preferences fetched successfully", data=preferences)
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting notification preferences: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
