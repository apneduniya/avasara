from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, HTTPException, Depends, Request, BackgroundTasks, Query
from fastapi_restful.cbv import cbv
from starlette.responses import Response

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.core.bot_auth import verify_bot_signature
from app.core.rate_limit import authenticated_rate_limit, critical_rate_limit
from shared.schemas.notification import (
    NotificationPreferencesResponse, 
    UpdateNotificationPreferencesRequest,
    ChannelStatus,
    DeliveryChannelStatusResponse,
    PokeConnectRequest,
    PokeConnectionResponse,
)
from shared.schemas.users_profile import PartialUserProfileUpdate, UpdateTelegramChatIdRequest, OpportunityDeliveryChannel
from app.type_defs.base import BackendAPIResponse
from app.service.users.profile import UsersProfileService, UserProfileNotFoundError
from app.repository.user_poke_credential import UserPokeCredentialRepository
from app.service.notification.poke import PokeAPIClient, PokeAPIError
from infra.config import config
from infra.postgres import get_db
from shared.utils.poke_credentials import PokeCredentialConfigError, encrypt_poke_api_key, poke_key_hint


notification_router = APIRouter()


@cbv(notification_router)
class NotificationController:
    def __init__(self):
        self.users_profile_service = UsersProfileService()
        self.poke_credentials = UserPokeCredentialRepository()
        self.poke_api = PokeAPIClient()

    @notification_router.get("/preferences", response_model=BackendAPIResponse[NotificationPreferencesResponse])
    @authenticated_rate_limit(requests=60, period=60)
    async def get_preferences(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get notification preferences for the authenticated user.
        """
        try:
            user_profile = await self.users_profile_service.get_user_profile(authenticated_user_id, session=db)
            
            preferences = NotificationPreferencesResponse(
                notifications_paused=user_profile.notifications_paused or False,
                notification_frequency=user_profile.notification_frequency or "realtime",
                opportunity_delivery_channel=user_profile.opportunity_delivery_channel
            )
            
            return BackendAPIResponse(
                success=True, 
                message="Notification preferences fetched successfully", 
                data=preferences
            )
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error getting notification preferences: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @notification_router.put("/preferences", response_model=BackendAPIResponse[NotificationPreferencesResponse])
    @authenticated_rate_limit(requests=20, period=60)
    async def update_preferences(
        self,
        update_request: UpdateNotificationPreferencesRequest,
        request: Request,
        response: Response,
        background_tasks: BackgroundTasks,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Update notification preferences for the authenticated user.
        """
        try:
            # Convert to PartialUserProfileUpdate for the service
            update_data = PartialUserProfileUpdate(
                notifications_paused=update_request.notifications_paused,
                notification_frequency=update_request.notification_frequency,
                opportunity_delivery_channel=update_request.opportunity_delivery_channel
            )
            
            updated_profile = await self.users_profile_service.update_user_profile_with_changes(
                user_id=authenticated_user_id,
                update_data=update_data,
                background_tasks=background_tasks,
                session=db
            )
            
            preferences = NotificationPreferencesResponse(
                notifications_paused=updated_profile.notifications_paused or False,
                notification_frequency=updated_profile.notification_frequency or "realtime",
                opportunity_delivery_channel=updated_profile.opportunity_delivery_channel
            )
            
            return BackendAPIResponse(
                success=True, 
                message="Notification preferences updated successfully", 
                data=preferences
            )
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error updating notification preferences: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @notification_router.get("/channels/status", response_model=BackendAPIResponse[DeliveryChannelStatusResponse])
    @authenticated_rate_limit(requests=60, period=60)
    async def get_channels_status(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db)
    ):
        """
        Get the status of all delivery channels (active, connected, or not_connected).
        """
        try:
            user_profile = await self.users_profile_service.get_user_profile(authenticated_user_id, session=db)
            channel = user_profile.opportunity_delivery_channel
            
            # Helper to safely parse channel info
            channel_info = OpportunityDeliveryChannel.model_validate(channel) if channel else OpportunityDeliveryChannel()
            preferred = channel_info.preferred_channel

            # Telegram Status Logic
            is_telegram_connected = bool(channel_info.telegram_chat_id and channel_info.telegram_username)
            telegram_status = ChannelStatus.NOT_CONNECTED
            if is_telegram_connected:
                telegram_status = ChannelStatus.ACTIVE if preferred == "telegram" else ChannelStatus.CONNECTED

            # WhatsApp Status Logic
            is_whatsapp_connected = bool(channel_info.whatsapp_phone_number and channel_info.whatsapp_verified)
            whatsapp_status = ChannelStatus.NOT_CONNECTED
            if is_whatsapp_connected:
                whatsapp_status = ChannelStatus.ACTIVE if preferred == "whatsapp" else ChannelStatus.CONNECTED

            poke_credential = await self.poke_credentials.get_by_user_id(authenticated_user_id, session=db)
            poke_status = ChannelStatus.NOT_CONNECTED
            if poke_credential and getattr(poke_credential, 'status', None) == "active":
                poke_status = ChannelStatus.ACTIVE if preferred == "poke" and channel_info.is_poke else ChannelStatus.CONNECTED
            elif poke_credential and getattr(poke_credential, 'status', None) == "error":
                poke_status = ChannelStatus.ERROR

            return BackendAPIResponse(
                success=True,
                message="Channel statuses fetched successfully",
                data=DeliveryChannelStatusResponse(
                    telegram=telegram_status,
                    whatsapp=whatsapp_status,
                    poke=poke_status,
                )
            )
        except Exception as e:
            logger.error(f"Error getting channel statuses: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @notification_router.post("/poke/connect", response_model=BackendAPIResponse[PokeConnectionResponse])
    @authenticated_rate_limit(requests=10, period=60)
    async def connect_poke(
        self,
        connect_request: PokeConnectRequest,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db),
    ):
        """Connect a user-provided Poke V2 API key for instant push alerts."""
        api_key = connect_request.api_key.strip()
        if not api_key:
            raise HTTPException(status_code=400, detail="Poke API key is required")

        try:
            hint = poke_key_hint(api_key)
            encrypted = encrypt_poke_api_key(api_key)

            if config.POKE_CONNECT_SEND_TEST_MESSAGE:
                await self.poke_api.send_connect_test_message(api_key=api_key)

            await self.poke_credentials.upsert_active(
                user_id=authenticated_user_id,
                encrypted_api_key=encrypted,
                key_hint=hint,
                session=db,
            )
            await self.users_profile_service.set_poke_delivery_channel(
                authenticated_user_id,
                enabled=True,
                key_hint=hint,
                session=db,
            )

            return BackendAPIResponse(
                success=True,
                message="Poke connected successfully",
                data=PokeConnectionResponse(status=ChannelStatus.ACTIVE, key_hint=hint),
            )
        except PokeCredentialConfigError:
            logger.error("POKE_CREDENTIAL_ENCRYPTION_KEY is not configured")
            raise HTTPException(status_code=500, detail="Poke credential encryption is not configured")
        except PokeAPIError as e:
            logger.warning("Poke connect test failed: %s", e)
            if e.status_code in {401, 403}:
                raise HTTPException(status_code=400, detail="Poke API key was rejected")
            if e.status_code == 429:
                raise HTTPException(status_code=429, detail="Poke API rate limit reached")
            raise HTTPException(status_code=502, detail="Unable to verify Poke API key")
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error connecting Poke: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @notification_router.delete("/poke/disconnect", response_model=BackendAPIResponse[PokeConnectionResponse])
    @authenticated_rate_limit(requests=10, period=60)
    async def disconnect_poke(
        self,
        request: Request,
        response: Response,
        authenticated_user_id: str = Depends(get_current_user_id),
        db: AsyncSession = Depends(get_db),
    ):
        """Revoke the stored Poke credential and remove Poke as active channel."""
        try:
            await self.poke_credentials.mark_revoked(authenticated_user_id, session=db)
            await self.users_profile_service.set_poke_delivery_channel(
                authenticated_user_id,
                enabled=False,
                session=db,
            )
            return BackendAPIResponse(
                success=True,
                message="Poke disconnected successfully",
                data=PokeConnectionResponse(status=ChannelStatus.NOT_CONNECTED),
            )
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error disconnecting Poke: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @notification_router.get("/telegram/bot-link", response_model=BackendAPIResponse[str])
    @authenticated_rate_limit(requests=30, period=60)
    async def get_telegram_bot_link(self, request: Request, response: Response):
        """Get the Telegram bot link."""
        bot_link = f"https://t.me/{config.BOT_USERNAME}"
        return BackendAPIResponse(success=True, message="Bot link fetched successfully", data=bot_link)

    @notification_router.get("/telegram/chat-id", response_model=BackendAPIResponse[int])
    async def get_chat_id(
        self,
        telegram_username: Optional[str] = Query(None),
        user_id: Optional[str] = Query(None),
        db: AsyncSession = Depends(get_db)
    ):
        """Get chat_id by Telegram username or User ID."""
        if user_id:
            try:
                chat_id = await self.users_profile_service.get_chat_id_by_user_id(user_id, session=db)
                return BackendAPIResponse(success=True, message="Chat ID fetched successfully", data=chat_id)
            except UserProfileNotFoundError:
                raise HTTPException(status_code=404, detail="Chat ID not found for this user.")

        if not telegram_username:
            raise HTTPException(status_code=400, detail="Either user_id or telegram_username must be provided")
        
        try:
            chat_id = await self.users_profile_service.get_chat_id_by_telegram_username(telegram_username, session=db)
            return BackendAPIResponse(success=True, message="Chat ID fetched successfully", data=chat_id)
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="Chat ID not found. User may not have started the bot yet.")
        except Exception as e:
            logger.error(f"Error fetching chat_id: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @notification_router.put("/telegram/chat-id", response_model=BackendAPIResponse)
    @critical_rate_limit(requests=5, period=60)
    async def update_telegram_chat_id(
        self,
        update_request: UpdateTelegramChatIdRequest,
        request: Request,
        response: Response,
        db: AsyncSession = Depends(get_db),
        _: Any = Depends(verify_bot_signature),
    ):
        """Update Telegram chat_id for a user. (Moved from users_profile)"""
        try:
            success = await self.users_profile_service.update_chat_id_by_telegram_username(
                update_request.telegram_username, 
                update_request.chat_id,
                session=db
            )
            if not success:
                raise HTTPException(status_code=404, detail="User not found")
            return BackendAPIResponse(success=True, message="Telegram chat_id updated successfully")
        except Exception as e:
            logger.error(f"Error updating telegram chat_id: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @notification_router.get("/telegram/preferences", response_model=BackendAPIResponse[NotificationPreferencesResponse])
    async def get_preferences_by_telegram(
        self,
        telegram_username: str = Query(..., description="Telegram username"),
        db: AsyncSession = Depends(get_db)
    ):
        """Get notification preferences by Telegram username. (Used by bot)"""
        try:
            user_profile = await self.users_profile_service.get_user_profile_by_telegram_username(telegram_username, session=db)
            
            preferences = NotificationPreferencesResponse(
                notifications_paused=user_profile.notifications_paused or False,
                notification_frequency=user_profile.notification_frequency or "realtime",
                opportunity_delivery_channel=user_profile.opportunity_delivery_channel
            )
            return BackendAPIResponse(success=True, message="Notification preferences fetched successfully", data=preferences)
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error getting notification preferences: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")

    @notification_router.put("/telegram/preferences", response_model=BackendAPIResponse)
    @critical_rate_limit(requests=10, period=60)
    async def update_preferences_by_telegram(
        self,
        update_request: UpdateNotificationPreferencesRequest,
        request: Request,
        response: Response,
        telegram_username: str = Query(..., description="Telegram username"),
        db: AsyncSession = Depends(get_db),
        _: Any = Depends(verify_bot_signature),
    ):
        """Update notification preferences by Telegram username. (Used by bot)"""
        try:
            await self.users_profile_service.update_notification_preferences_by_username(
                telegram_username=telegram_username,
                notifications_paused=update_request.notifications_paused,
                notification_frequency=update_request.notification_frequency,
                session=db
            )
            return BackendAPIResponse(success=True, message="Notification preferences updated successfully")
        except UserProfileNotFoundError:
            raise HTTPException(status_code=404, detail="User profile not found")
        except Exception as e:
            logger.error(f"Error updating notification preferences: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail="Internal server error")
