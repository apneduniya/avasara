from typing import List, Any
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import BackgroundTasks
from app.core.logging import logger
from shared.schemas.users_profile import UserProfileSchema, PartialUserProfileUpdate, UpdateUserLocationRequest
from app.repository.users_profile import UsersProfileRepository
from app.service.core.queue_publisher import QueuePublisher
from shared.constants.timestamp import utc_now
from datetime import timedelta
from sqlalchemy.orm.attributes import flag_modified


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
        self.queue_publisher = QueuePublisher()
    
    async def get_users_by_skill(self, skill: str, session: AsyncSession | None = None) -> List[UserProfileSchema]:
        """Get users by skill."""
        try:
            users_orm = await self.users_profile_repository.get_users_by_skill(skill, session=session)
            return list(users_orm)
        except Exception as e:
            logger.error(f"Error getting users by skill {skill}: {e}", exc_info=True)
            raise

    async def create_user_profile(self, user_data: UserProfileSchema, background_tasks: BackgroundTasks, session: AsyncSession | None = None):
        """Create a user profile."""
        try:
            user_profile = await self.onboarding_status(user_data.user_id, session=session)
            if user_profile:
                logger.warning(f"User profile already exists for user_id: {user_data.user_id}")
                raise UserProfileAlreadyExistsError()

            await self.users_profile_repository.save(user_data.to_orm(), session=session)

            # Trigger background recompute
            background_tasks.add_task(
                self.queue_publisher.publish_recompute_job,
                user_id=user_data.user_id,
                reason="user_onboarding",
            )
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

    async def get_chat_id_by_user_id(self, user_id: str, session: AsyncSession | None = None) -> int | None:
        """Get chat_id by User ID."""
        try:
            user_profile = await self.users_profile_repository.get_by_user_id(user_id, session=session)
            if not user_profile:
                raise UserProfileNotFoundError(f"User profile not found for user_id: {user_id}")
            
            # Check opportunity_delivery_channel for telegram_chat_id
            channel = user_profile.opportunity_delivery_channel
            if isinstance(channel, dict) and channel is not None:
                chat_id = channel.get('telegram_chat_id')
                if chat_id:
                    return chat_id
            
            raise UserProfileNotFoundError(f"Chat ID not found for user_id: {user_id}")
        except Exception as e:
            logger.error(f"Error getting chat_id by user_id {user_id}: {e}", exc_info=True)
            raise

    async def update_chat_id_by_telegram_username(self, telegram_username: str, chat_id: int, session: AsyncSession | None = None) -> bool:
        """Update chat_id by Telegram username."""
        try:
            return await self.users_profile_repository.update_chat_id_by_username(telegram_username, chat_id, session=session)
        except Exception as e:
            logger.error(f"Error updating chat_id by Telegram username {telegram_username}: {e}", exc_info=True)
            raise

    def _validate_delivery_channel(self, channel_data: dict[str, Any]) -> dict[str, str | None]:
        """
        Validate and normalize delivery channel data.
        Ensures only one channel is enabled and preferred_channel is set correctly.

        Args:
            channel_data: Delivery channel data from update

        Returns:
            Normalized delivery channel data
        """
        # Ensure only one primary push channel is enabled at a time
        is_telegram = channel_data.get('is_telegram', False)
        is_whatsapp = channel_data.get('is_whatsapp', False)
        is_poke = channel_data.get('is_poke', False)

        enabled = [name for name, flag in [("telegram", is_telegram), ("whatsapp", is_whatsapp), ("poke", is_poke)] if flag]
        if len(enabled) > 1:
            preferred = channel_data.get('preferred_channel')
            selected = preferred if preferred in enabled else enabled[-1]
            logger.warning("Multiple delivery channels enabled, keeping preferred channel %s active", selected)
            is_telegram = selected == "telegram"
            is_whatsapp = selected == "whatsapp"
            is_poke = selected == "poke"

        # Set preferred_channel based on enabled channel
        if is_telegram:
            channel_data['preferred_channel'] = 'telegram'
        elif is_whatsapp:
            channel_data['preferred_channel'] = 'whatsapp'
        elif is_poke:
            channel_data['preferred_channel'] = 'poke'
        else:
            # No channel enabled, keep existing preferred_channel or set to None
            if 'preferred_channel' not in channel_data:
                channel_data['preferred_channel'] = None

        # Reset flags for disabled channels
        if not is_telegram:
            channel_data['is_telegram'] = False
        if not is_whatsapp:
            channel_data['is_whatsapp'] = False
        if not is_poke:
            channel_data['is_poke'] = False

        return channel_data

    async def update_user_profile_with_changes(
        self,
        user_id: str,
        update_data: PartialUserProfileUpdate,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> UserProfileSchema:
        """
        Update user profile and handle change detection and background tasks.

        Returns:
            UserProfileSchema containing updated profile
        """
        try:
            # Get existing profile
            existing_profile = await self.get_user_profile(user_id, session=session)
            existing_dict = existing_profile.model_dump(exclude={'id', 'created_at', 'updated_at', 'onboarding_status'})
            update_dict = update_data.model_dump(exclude_unset=True, exclude_none=False)

            # Handle opportunity_delivery_channel merging with validation
            if 'opportunity_delivery_channel' in update_dict and update_dict['opportunity_delivery_channel'] is not None:
                existing_channel = existing_dict.get('opportunity_delivery_channel') or {}
                update_channel = update_dict['opportunity_delivery_channel']

                if isinstance(existing_channel, dict) and isinstance(update_channel, dict):
                    # Merge existing and update data
                    merged_channel = {**existing_channel, **update_channel}

                    # Validate and normalize the delivery channel
                    merged_channel = self._validate_delivery_channel(merged_channel)

                    update_dict['opportunity_delivery_channel'] = merged_channel

            # Check if a delivery channel has been connected before
            existing_channel_info = existing_dict.get('opportunity_delivery_channel') or {}
            was_already_onboarded = existing_channel_info.get('has_delivery_channel_connected_before', False)

            # Detect new delivery channel connection
            newly_connected_channels = []

            if 'opportunity_delivery_channel' in update_dict and update_dict['opportunity_delivery_channel'] is not None:
                update_channel = update_dict['opportunity_delivery_channel']
                
                if isinstance(existing_channel_info, dict) and isinstance(update_channel, dict):
                    # Check Telegram
                    if update_channel.get('is_telegram', False) and not existing_channel_info.get('is_telegram', False):
                        newly_connected_channels.append('telegram')
                    # Check WhatsApp
                    if update_channel.get('is_whatsapp', False) and not existing_channel_info.get('is_whatsapp', False):
                        newly_connected_channels.append('whatsapp')
                    # If connecting for the first time, mark as onboarded in the channel JSON
                    if not was_already_onboarded and (
                        update_channel.get('is_telegram', False)
                        or update_channel.get('is_whatsapp', False)
                        or update_channel.get('is_poke', False)
                    ):
                        update_channel['has_delivery_channel_connected_before'] = True # type: ignore
                        update_dict['opportunity_delivery_channel'] = update_channel

            # Merge data
            merged_dict = {**existing_dict, **update_dict}
            merged_dict['user_id'] = user_id
            full_update_data = UserProfileSchema(**merged_dict)
            
            # Detect changes
            skills_changed = ('key_skills' in update_dict and 
                            set(update_dict.get('key_skills', [])) != set(existing_profile.key_skills or []))
            location_changed = (('city' in update_dict and update_dict.get('city') != existing_profile.city) or
                              ('current_city' in update_dict and update_dict.get('current_city') != existing_profile.current_city))
            country_changed = (('country' in update_dict and update_dict.get('country') != existing_profile.country) or
                             ('current_country' in update_dict and update_dict.get('current_country') != existing_profile.current_country))

            # Update profile
            updated_profile = await self.update_user_profile(user_id, full_update_data, session=session)
            
            # Trigger appropriate background tasks
            if newly_connected_channels:
                # If they hadn't completed onboarding before, this is the first time.
                is_first_connection = not was_already_onboarded
                
                for channel in newly_connected_channels:
                    background_tasks.add_task(
                        self.queue_publisher.publish_welcome_match_job,
                        user_id=user_id,
                        channel_type=channel,
                        is_first_connection=is_first_connection
                    )

            if skills_changed:
                background_tasks.add_task(
                    self.queue_publisher.publish_recompute_job, 
                    user_id=user_id, 
                    reason="profile_update",
                    change_type="skills"
                )
            elif location_changed or country_changed:
                background_tasks.add_task(
                    self.queue_publisher.publish_recompute_job, 
                    user_id=user_id, 
                    reason="profile_update",
                    change_type="location"
                )
            
            return updated_profile
            
        except Exception as e:
            logger.error(f"Error updating user profile with changes for user_id {user_id}: {e}", exc_info=True)
            raise

    async def update_notification_preferences_by_username(
        self,
        telegram_username: str,
        notifications_paused: bool | None = None,
        notification_frequency: str | None = None,
        session: AsyncSession | None = None
    ) -> UserProfileSchema:
        """
        Update notification preferences for a user by telegram username.
        
        Args:
            telegram_username: User's telegram username
            notifications_paused: Whether notifications are paused
            notification_frequency: Notification frequency (realtime/daily/weekly)
            session: Database session
            
        Returns:
            Updated user profile
        """
        try:
            # Get user profile by telegram username
            user_profile = await self.get_user_profile_by_telegram_username(
                telegram_username, session=session
            )
            
            # Create update data
            update_data = PartialUserProfileUpdate()
            if notifications_paused is not None:
                update_data.notifications_paused = notifications_paused
            if notification_frequency:
                from typing import cast, Literal
                update_data.notification_frequency = cast(
                    Literal["realtime", "daily", "weekly"], 
                    notification_frequency
                )
            
            # Convert to full schema for update
            update_dict = update_data.model_dump(exclude_unset=True, exclude_none=False)
            existing_dict = user_profile.model_dump(exclude={'id', 'created_at', 'updated_at', 'onboarding_status'})
            merged_dict = {**existing_dict, **update_dict}
            full_update_data = UserProfileSchema(**merged_dict)
            
            # Update profile
            updated_profile = await self.update_user_profile(
                user_profile.user_id, 
                full_update_data, 
                session=session
            )
            
            return updated_profile
            
        except Exception as e:
            logger.error(f"Error updating notification preferences for username {telegram_username}: {e}", exc_info=True)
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

    async def update_current_location(
        self,
        user_id: str,
        location_data: UpdateUserLocationRequest,
        background_tasks: BackgroundTasks,
        session: AsyncSession | None = None
    ) -> tuple[bool, str]:
        """
        Update user's current location.
        Limited to once per day.
        """
        try:
            user_profile = await self.users_profile_repository.get_by_user_id(user_id, session=session)
            if not user_profile:
                raise UserProfileNotFoundError()

            now = utc_now()
            last_location_update_at = getattr(user_profile, "last_location_update_at", None)
            if last_location_update_at is not None:
                # Check if last update was less than 24 hours ago
                if now - last_location_update_at < timedelta(days=1):
                    return False, "Location can only be updated once every 24 hours"

            # Update current location fields
            setattr(user_profile, "current_city", location_data.city)
            setattr(user_profile, "current_country", location_data.country)
            setattr(user_profile, "current_latitude", location_data.latitude)
            setattr(user_profile, "current_longitude", location_data.longitude)
            setattr(user_profile, "last_location_update_at", now)

            # Save changes
            await self.users_profile_repository.save(user_profile, session=session)

            # Trigger background recompute for location-based opportunities
            background_tasks.add_task(
                self.queue_publisher.publish_recompute_job,
                user_id=user_id,
                reason="location_update",
                change_type="location"
            )

            return True, "Current location updated successfully"
        except Exception as e:
            logger.error(f"Error updating current location for user {user_id}: {e}", exc_info=True)
            raise

    async def set_poke_delivery_channel(
        self,
        user_id: str,
        *,
        enabled: bool,
        key_hint: str | None = None,
        session: AsyncSession | None = None,
    ) -> UserProfileSchema:
        """Enable or disable Poke in the delivery-channel JSON without storing secrets."""
        try:
            user_profile = await self.users_profile_repository.get_by_user_id(user_id, session=session)
            if not user_profile:
                raise UserProfileNotFoundError()

            channel = user_profile.opportunity_delivery_channel
            channel_data: dict[str, Any] = dict(channel) if isinstance(channel, dict) else {}

            if enabled:
                channel_data.update(
                    {
                        "is_poke": True,
                        "poke_key_hint": key_hint,
                        "preferred_channel": "poke",
                        "is_telegram": False,
                        "is_whatsapp": False,
                        "has_delivery_channel_connected_before": True,
                    }
                )
                if not getattr(user_profile, 'onboarding_completed', False):
                    setattr(user_profile, "onboarding_completed", True)
                    setattr(user_profile, "onboarding_completed_at", utc_now())
            else:
                channel_data["is_poke"] = False
                channel_data["poke_key_hint"] = None
                if channel_data.get("preferred_channel") == "poke":
                    channel_data["preferred_channel"] = None

            setattr(user_profile, "opportunity_delivery_channel", channel_data)
            flag_modified(user_profile, "opportunity_delivery_channel")
            await self.users_profile_repository.save(user_profile, session=session)

            updated_schema = UserProfileSchema.from_orm_entity(user_profile)
            updated_schema.onboarding_status = True
            return updated_schema
        except Exception as e:
            logger.error(f"Error setting Poke delivery channel for user {user_id}: {e}", exc_info=True)
            raise
