from typing import List

from fastapi import APIRouter, HTTPException, Query, Depends, BackgroundTasks, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.core.bot_auth import verify_bot_signature
from app.models.core.pageable import PageRequestSchema
from app.schemas.users_profile import UserProfileSchema, RequestUserOnboarding, PartialUserProfileUpdate, UpdateTelegramChatIdRequest
from pydantic import BaseModel
from app.service.opportunity.recompute import RecomputeForYouService
from app.type_defs.base import BackendAPIResponse
from app.service.users.profile import UsersProfileService, UserProfileAlreadyExistsError, UserProfileNotFoundError
from app.utils.country_currency import get_currency_from_country
from app.core.rate_limit import critical_rate_limit, authenticated_rate_limit, public_rate_limit
from app.core.metrics import (
    track_user_onboarding,
    track_user_profile_update,
    track_invite_code_created
)
from app.config.settings import config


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
        self.recompute_service = RecomputeForYouService()

    @users_profile_router.get("/get-chat-id-by-username", response_model=BackendAPIResponse[int])
    @critical_rate_limit(requests=10, period=60)  # Bot endpoint - limit to 10/min
    async def get_chat_id_by_username(
        self,
        request: Request,
        response: Response,
        telegram_username: str = Query(..., description="Telegram username"),
    ):
        """
        Get chat_id by Telegram username.
        
        This endpoint is used by the Telegram bot to retrieve a user's chat_id
        from their profile. The chat_id is stored when the user starts the bot.
        
        Note: This endpoint does not require authentication as it's called by the bot.
        """
        logger.info(f"Fetching chat_id for telegram username: {telegram_username}")
        
        if not telegram_username or not telegram_username.strip():
            logger.warning("Empty telegram username provided")
            raise HTTPException(status_code=400, detail="Telegram username cannot be empty")
        
        try:
            chat_id = await self.users_profile_service.get_chat_id_by_telegram_username(telegram_username)
            
            if chat_id is None:
                logger.warning(f"No chat_id found for telegram username: {telegram_username}")
                raise HTTPException(status_code=404, detail="Chat ID not found. User may not have started the bot yet.")
            
            logger.info(f"Successfully retrieved chat_id {chat_id} for username: {telegram_username}")
            return BackendAPIResponse(
                success=True,
                message="Chat ID fetched successfully",
                data=chat_id
            )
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
            
            # Track metrics
            if config.METRICS_ENABLED:
                track_user_onboarding("success")
            
            # Track PostHog events
            try:
                from app.utils.posthog_client import track_onboarding_completed, track_user_signup
                
                # Track user signup (for retention calculation)
                telegram_username = None
                if user_data.delivery_channel and hasattr(user_data.delivery_channel, 'telegram_username'):
                    telegram_username = user_data.delivery_channel.telegram_username
                
                await track_user_signup(
                    user_id=authenticated_user_id,
                    email=user_data.email,
                    telegram_username=telegram_username,
                    invited_by_user_id=user_data.invited_by_user_id,
                )
                
                # Track onboarding completion
                await track_onboarding_completed(
                    user_id=authenticated_user_id,
                    skills_count=len(user_data.key_skills),
                    professional_status=user_data.professional_status,
                )
            except Exception as e:
                logger.warning(f"Failed to track PostHog onboarding events: {e}")
            
            # Trigger background recompute of personalized opportunities
            logger.info(f"Triggering background recompute for user {authenticated_user_id} after onboarding")
            background_tasks.add_task(
                self.recompute_service.recompute_for_user,
                authenticated_user_id
            )
            
            return BackendAPIResponse(success=True, message="User onboarding successful")
        except UserProfileAlreadyExistsError:
            logger.warning(f"User profile already exists for user_id: {authenticated_user_id}")
            if config.METRICS_ENABLED:
                track_user_onboarding("already_exists")
            raise HTTPException(status_code=400, detail="User profile already exists")
        except Exception as e:
            logger.error(f"Error onboarding user: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))

    @users_profile_router.get('/onboarding-status', response_model=BackendAPIResponse[bool], status_code=200)
    @authenticated_rate_limit(requests=30, period=60)  # Can be checked frequently
    async def has_onboarding_completed(
        self,
        request: Request,
        response: Response,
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
    @authenticated_rate_limit(requests=60, period=60)  # Profile can be fetched frequently
    async def get_user_profile(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Get the authenticated user's profile.
        
        Requires authentication. Returns the profile for the authenticated user.
        
        Performance: This endpoint is optimized for speed:
        - Direct indexed DB query (user_id is indexed)
        - No dependencies on background jobs
        - No external API calls
        - Fast response time critical for preventing redirect loops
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
    @authenticated_rate_limit(requests=30, period=60)  # Moderate rate limit
    async def get_invited_users(
        self,
        request: Request,
        response: Response,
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
    @authenticated_rate_limit(requests=60, period=60)  # Count can be checked frequently
    async def count_invited_users(
        self,
        request: Request,
        response: Response,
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
    @authenticated_rate_limit(requests=20, period=60)  # Profile updates should be limited
    async def update_user_profile(
        self,
        update_data: PartialUserProfileUpdate,
        request: Request,
        response: Response,
        background_tasks: BackgroundTasks,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Update the authenticated user's profile.
        
        Requires authentication. Only updates fields provided in the request (partial updates supported).
        If key_skills or preferred_currency change, triggers background recompute of personalized opportunities.
        """
        logger.info(f"Updating user profile for authenticated user: {authenticated_user_id}")
        
        try:
            # Get existing profile to compare changes and merge with updates
            existing_profile = await self.users_profile_service.get_user_profile(authenticated_user_id)
            
            # Merge partial update with existing profile data
            # Convert existing profile to dict, then update with partial data
            existing_dict = existing_profile.model_dump(exclude={'id', 'created_at', 'updated_at', 'onboarding_status'})
            update_dict = update_data.model_dump(exclude_unset=True, exclude_none=False)
            
            # Handle nested object merging (e.g., opportunity_delivery_channel)
            # If update_dict has opportunity_delivery_channel, merge it with existing one
            if 'opportunity_delivery_channel' in update_dict and update_dict['opportunity_delivery_channel'] is not None:
                existing_channel = existing_dict.get('opportunity_delivery_channel') or {}
                update_channel = update_dict['opportunity_delivery_channel']
                
                # model_dump() already converts nested BaseModel to dict, so both should be dicts
                if isinstance(existing_channel, dict) and isinstance(update_channel, dict):
                    # Merge nested dict: update values override existing ones
                    merged_channel = {**existing_channel, **update_channel}
                    update_dict['opportunity_delivery_channel'] = merged_channel
            
            # Merge: partial update overrides existing values
            merged_dict = {**existing_dict, **update_dict}
            merged_dict['user_id'] = authenticated_user_id
            
            # Create full UserProfileSchema from merged data for validation
            full_update_data = UserProfileSchema(**merged_dict)
            
            # Check if key_skills or preferred_currency changed
            # Use update_dict to check what was actually updated
            skills_changed = (
                'key_skills' in update_dict and
                set(update_dict.get('key_skills', [])) != set(existing_profile.key_skills)
            )
            currency_changed = (
                'preferred_currency' in update_dict and
                update_dict.get('preferred_currency') != existing_profile.preferred_currency
            )
            
            # Update profile
            updated_profile = await self.users_profile_service.update_user_profile(
                authenticated_user_id,
                full_update_data
            )
            
            # Track metrics
            if config.METRICS_ENABLED:
                update_type = "partial"
                if skills_changed and currency_changed:
                    update_type = "skills_currency"
                elif skills_changed:
                    update_type = "skills"
                elif currency_changed:
                    update_type = "currency"
                track_user_profile_update(update_type)
            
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
    
    @users_profile_router.put("/update-telegram-chat-id", response_model=BackendAPIResponse, status_code=200)
    @critical_rate_limit(requests=5, period=60)
    async def update_telegram_chat_id(
        self,
        update_telegram_chat_id_request: UpdateTelegramChatIdRequest,
        request: Request,
        response: Response,
        _: None = Depends(verify_bot_signature),
    ):
        """
        Update Telegram chat_id for a user by their username.
        
        This endpoint is called by the Telegram bot when a user starts the bot.
        It stores the chat_id so the bot can send messages to the user.
        
        Note: This endpoint requires HMAC signature verification via X-Bot-Signature header.
        The bot must sign the request body with BOT_SECRET_KEY using HMAC-SHA256.
        """
        # FastAPI already parsed and validated the request body into update_telegram_chat_id_request
        update_request = update_telegram_chat_id_request
        
        logger.info(f"Updating telegram chat_id for username: {update_request.telegram_username}, chat_id: {update_request.chat_id}")
        
        if not update_request.telegram_username or not update_request.telegram_username.strip():
            logger.warning("Empty telegram username provided")
            raise HTTPException(status_code=400, detail="Telegram username cannot be empty")
        
        try:
            success = await self.users_profile_service.update_chat_id_by_telegram_username(
                update_request.telegram_username, 
                update_request.chat_id
            )
            
            if not success:
                logger.warning(f"Failed to update chat_id for username: {update_request.telegram_username}")
                raise HTTPException(status_code=404, detail="User not found with this Telegram username")
            
            logger.info(f"Successfully updated chat_id {update_request.chat_id} for username: {update_request.telegram_username}")
            return BackendAPIResponse(
                success=True,
                message="Telegram chat_id updated successfully"
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error updating telegram chat_id for username {update_request.telegram_username}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Error updating telegram chat_id: {e}")
    
    @users_profile_router.put("/preferences/notifications", response_model=BackendAPIResponse, status_code=200)
    @critical_rate_limit(requests=10, period=60)
    async def update_notification_preferences(
        self,
        update_request: UpdateNotificationPreferencesRequest,
        request: Request,
        response: Response,
        _: None = Depends(verify_bot_signature),
    ):
        """
        Update notification preferences for a user by their Telegram username.
        
        This endpoint is called by the Telegram bot when users change their notification settings.
        Requires HMAC signature verification.
        """
        logger.info(f"Updating notification preferences for username: {update_request.telegram_username}")
        
        try:
            # Get user profile by telegram username
            user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(
                update_request.telegram_username
            )
            
            if not user_profile:
                logger.warning(f"User not found with telegram username: {update_request.telegram_username}")
                raise HTTPException(status_code=404, detail="User not found with this Telegram username")
            
            # Build update data
            update_data = PartialUserProfileUpdate()
            if update_request.notifications_paused is not None:
                update_data.notifications_paused = update_request.notifications_paused
            if update_request.notification_frequency is not None:
                if update_request.notification_frequency not in ["realtime", "daily", "weekly"]:
                    raise HTTPException(status_code=400, detail="Invalid notification_frequency. Must be 'realtime', 'daily', or 'weekly'")
                update_data.notification_frequency = update_request.notification_frequency
            
            # Update profile
            await self.users_profile_service.update_user_profile(user_profile.user_id, update_data)
            
            logger.info(f"Successfully updated notification preferences for username: {update_request.telegram_username}")
            return BackendAPIResponse(
                success=True,
                message="Notification preferences updated successfully"
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error updating notification preferences for username {update_request.telegram_username}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Error updating notification preferences: {e}")
    
    @users_profile_router.get("/preferences/notifications", response_model=BackendAPIResponse[NotificationPreferencesResponse], status_code=200)
    @critical_rate_limit(requests=10, period=60)
    async def get_notification_preferences(
        self,
        request: Request,
        response: Response,
        telegram_username: str = Query(..., description="Telegram username"),
    ):
        """
        Get notification preferences for a user by their Telegram username.
        
        This endpoint is used by the Telegram bot to retrieve user preferences.
        """
        logger.info(f"Getting notification preferences for telegram username: {telegram_username}")
        
        try:
            user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(telegram_username)
            
            if not user_profile:
                logger.warning(f"User not found with telegram username: {telegram_username}")
                raise HTTPException(status_code=404, detail="User not found with this Telegram username")
            
            preferences = NotificationPreferencesResponse(
                notifications_paused=user_profile.notifications_paused or False,
                notification_frequency=user_profile.notification_frequency or "realtime"
            )
            
            return BackendAPIResponse(
                success=True,
                message="Notification preferences fetched successfully",
                data=preferences
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting notification preferences for username {telegram_username}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Error getting notification preferences: {e}")