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
from app.service.core.queue_publisher import QueuePublisher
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
        self.queue_publisher = QueuePublisher()

    @users_profile_router.get("/get-chat-id-by-username", response_model=BackendAPIResponse[int])
    # @critical_rate_limit(requests=10, period=60)  # Bot endpoint - limit to 10/min
    async def get_chat_id_by_username(
        self,
        request: Request,
        response: Response,
        telegram_username: str = Query(..., description="Telegram username"),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get chat_id by Telegram username.
        """
        logger.info(f"Fetching chat_id for telegram username: {telegram_username}")
        
        if not telegram_username or not telegram_username.strip():
            logger.warning("Empty telegram username provided")
            raise HTTPException(status_code=400, detail="Telegram username cannot be empty")
        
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
            await self.users_profile_service.create_user_profile(data, session=db)
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_user_onboarding("success")
            
            # Trigger background recompute
            background_tasks.add_task(
                self.queue_publisher.publish_recompute_job,
                user_id=authenticated_user_id,
                reason="user_onboarding",
            )
            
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
            existing_profile = await self.users_profile_service.get_user_profile(authenticated_user_id, session=db)
            existing_dict = existing_profile.model_dump(exclude={'id', 'created_at', 'updated_at', 'onboarding_status'})
            update_dict = update_data.model_dump(exclude_unset=True, exclude_none=False)
            
            if 'opportunity_delivery_channel' in update_dict and update_dict['opportunity_delivery_channel'] is not None:
                existing_channel = existing_dict.get('opportunity_delivery_channel') or {}
                update_channel = update_dict['opportunity_delivery_channel']
                if isinstance(existing_channel, dict) and isinstance(update_channel, dict):
                    update_dict['opportunity_delivery_channel'] = {**existing_channel, **update_channel}
            
            merged_dict = {**existing_dict, **update_dict}
            merged_dict['user_id'] = authenticated_user_id
            full_update_data = UserProfileSchema(**merged_dict)
            
            skills_changed = ('key_skills' in update_dict and set(update_dict.get('key_skills', [])) != set(existing_profile.key_skills))
            currency_changed = ('preferred_currency' in update_dict and update_dict.get('preferred_currency') != existing_profile.preferred_currency)
            
            updated_profile = await self.users_profile_service.update_user_profile(authenticated_user_id, full_update_data, session=db)
            
            if config.METRICS_ENABLED:
                track_user_profile_update("partial")
            
            if skills_changed or currency_changed:
                background_tasks.add_task(self.queue_publisher.publish_recompute_job, user_id=authenticated_user_id, reason="profile_update")
            
            return BackendAPIResponse[UserProfileSchema](success=True, message="User profile updated successfully", data=updated_profile)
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
            user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(
                update_request.telegram_username, session=db
            )
            update_data = PartialUserProfileUpdate()
            if update_request.notifications_paused is not None:
                update_data.notifications_paused = update_request.notifications_paused
            if update_request.notification_frequency:
                update_data.notification_frequency = cast(Literal["realtime", "daily", "weekly"], update_request.notification_frequency)
            
            await self.users_profile_service.update_user_profile(user_profile.user_id, UserProfileSchema(**update_data.model_dump()), session=db)
            return BackendAPIResponse(success=True, message="Notification preferences updated successfully")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error updating notification preferences: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
    
    @users_profile_router.get("/preferences/notifications", response_model=BackendAPIResponse[NotificationPreferencesResponse], status_code=200)
    # @critical_rate_limit(requests=10, period=60)
    async def get_notification_preferences(
        self,
        request: Request,
        response: Response,
        telegram_username: str = Query(..., description="Telegram username"),
        db: AsyncSession = Depends(get_db)
    ):
        """Get notification preferences for a user."""
        try:
            await self.users_profile_service.get_chat_id_by_telegram_username(telegram_username, session=db)
            
            user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(telegram_username, session=db)
            preferences = NotificationPreferencesResponse(
                notifications_paused=user_profile.notifications_paused or False,
                notification_frequency=user_profile.notification_frequency or "realtime"
            )
            return BackendAPIResponse(success=True, message="Notification preferences fetched successfully", data=preferences)
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found with this Telegram username")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting notification preferences: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
