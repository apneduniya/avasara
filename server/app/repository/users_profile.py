from typing import Optional, List

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import JSONB

from app.models.repository.users_profile import UserProfileOrm
from app.repository.core.repository import GenericRepository
from app.repository.core.session import get_db_session
from app.core.logging import logger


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
            return result.scalars().all()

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

