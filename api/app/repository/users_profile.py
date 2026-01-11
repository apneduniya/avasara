from typing import Optional, List, cast

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm.attributes import flag_modified

from shared.models.users_profile import UserProfileOrm
from repository.base import GenericRepository
from infra.postgres.session import get_db_session
from core.logging import logger


class UsersProfileRepository(GenericRepository[UserProfileOrm]):
    def __init__(self):
        super().__init__(UserProfileOrm)
        logger.debug("Initialized UsersProfileRepository")

    async def get_by_email(self, email: str) -> Optional[UserProfileOrm]:
        if not email or not email.strip():
            return None
        async with get_db_session() as session:
            stmt = select(UserProfileOrm).where(UserProfileOrm.email == email)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: str) -> Optional[UserProfileOrm]:
        if not user_id or not user_id.strip():
            return None
        async with get_db_session() as session:
            stmt = select(UserProfileOrm).where(
                UserProfileOrm.user_id == user_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def get_invited_users(self, inviter_user_id: str) -> List[UserProfileOrm]:
        """
        Get all users invited by a specific user.

        Args:
            inviter_user_id (str): The user_id of the person who invited others

        Returns:
            List[UserProfileOrm]: List of user profiles invited by this user
        """
        if not inviter_user_id or not inviter_user_id.strip():
            return []
        async with get_db_session() as session:
            stmt = select(UserProfileOrm).where(
                UserProfileOrm.invited_by_user_id == inviter_user_id
            ).order_by(UserProfileOrm.created_at.desc())
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def count_invited_users(self, inviter_user_id: str) -> int:
        """
        Count how many users a specific user has invited.

        Args:
            inviter_user_id (str): The user_id of the person who invited others

        Returns:
            int: Number of users invited by this user
        """
        if not inviter_user_id or not inviter_user_id.strip():
            return 0
        async with get_db_session() as session:
            stmt = select(func.count()).select_from(UserProfileOrm).where(
                UserProfileOrm.invited_by_user_id == inviter_user_id
            )
            result = await session.execute(stmt)
            return result.scalar() or 0

    async def get_by_telegram_username(self, telegram_username: str) -> Optional[UserProfileOrm]:
        """
        Get user profile by Telegram username (case-insensitive).
        """

        if not telegram_username or not telegram_username.strip():
            return None

        # Normalize username
        normalized_username = telegram_username.strip().lstrip("@").lower()

        async with get_db_session() as session:
            stmt = (
                select(UserProfileOrm)
                .where(
                    func.lower(
                        UserProfileOrm.opportunity_delivery_channel.op("->>")(
                            "telegram_username"
                        )
                    )
                    == normalized_username
                )
            )

            result = await session.execute(stmt)
            users = result.scalars().all()

            if len(users) > 1:
                logger.error(
                    f"Duplicate telegram_username found: {normalized_username}"
                )
                # choose a policy:
                return users[0]  # or raise custom exception

            return users[0] if users else None

    async def get_chat_id_by_telegram_username(self, telegram_username: str) -> Optional[int]:
        """
        Get chat_id by Telegram username.
        
        Args:
            telegram_username: The Telegram username (with or without @ prefix)
            
        Returns:
            Optional[int]: The telegram_chat_id if found, None otherwise
        """
        if not telegram_username or not telegram_username.strip():
            return None

        # Normalize username
        normalized_username = telegram_username.strip().lstrip("@").lower()

        async with get_db_session() as session:
            stmt = (
                select(UserProfileOrm)
                .where(
                    func.lower(
                        UserProfileOrm.opportunity_delivery_channel.op("->>")(
                            "telegram_username"
                        )
                    )
                    == normalized_username
                )
            )

            result = await session.execute(stmt)
            user = result.scalar_one_or_none()

            if user is None:
                return None

            # Extract chat_id from opportunity_delivery_channel JSON
            channel = user.opportunity_delivery_channel
            if isinstance(channel, dict):
                chat_id = channel.get("telegram_chat_id")
                return chat_id if chat_id is not None else None

            return None

    async def update_chat_id_by_username(self, telegram_username: str, chat_id: int) -> bool:
        """
        Update Telegram chat_id for a user by their username.
        
        This method updates the telegram_chat_id in the opportunity_delivery_channel
        JSON field for the user with the given telegram_username.
        
        Args:
            telegram_username: The Telegram username (with or without @ prefix)
            chat_id: The Telegram chat_id to store
            
        Returns:
            bool: True if successful, False if user not found or update failed
        """
        if not telegram_username or not telegram_username.strip():
            logger.warning("Empty telegram_username provided for chat_id update")
            return False

        # Normalize username
        normalized_username = telegram_username.strip().lstrip("@").lower()

        try:
            async with get_db_session() as session:
                # Get user by telegram username within the same session
                stmt = (
                    select(UserProfileOrm)
                    .where(
                        func.lower(
                            UserProfileOrm.opportunity_delivery_channel.op("->>")(
                                "telegram_username"
                            )
                        )
                        == normalized_username
                    )
                )

                result = await session.execute(stmt)
                user: UserProfileOrm = result.scalar_one_or_none()

                if user is None:
                    logger.warning(f"No user found with telegram_username: {telegram_username}")
                    return False

                # Update the chat_id in opportunity_delivery_channel
                channel = cast(dict | None, user.opportunity_delivery_channel) or {}
                if isinstance(channel, dict):
                    channel["telegram_chat_id"] = chat_id
                    setattr(user, 'opportunity_delivery_channel', channel)
                    # Mark the JSON field as modified so SQLAlchemy detects the change
                    flag_modified(user, "opportunity_delivery_channel")
                    
                    # Mark onboarding as completed if not already done
                    onboarding_completed = cast(bool, user.onboarding_completed)
                    if not onboarding_completed:
                        from datetime import datetime, timezone
                        setattr(user, 'onboarding_completed', True)
                        setattr(user, 'onboarding_completed_at', datetime.now(timezone.utc))
                    
                    session.add(user)
                    await session.flush()
                    await session.commit()
                    logger.info(f"Successfully updated chat_id {chat_id} for username: {telegram_username}")
                    return True
                else:
                    logger.error(f"Invalid delivery channel format for username: {telegram_username}")
                    return False

        except Exception as e:
            logger.error(f"Error updating chat_id for username {telegram_username}: {e}", exc_info=True)
            return False

