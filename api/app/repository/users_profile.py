from typing import List, cast
from contextlib import AsyncExitStack

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from shared.models.users_profile import UserProfileOrm
from app.repository.base import GenericRepository
from infra.postgres.session import get_db_session
from app.core.logging import logger
from shared.constants.timestamp import utc_now


class UsersProfileRepository(GenericRepository[UserProfileOrm]):
    def __init__(self):
        super().__init__(UserProfileOrm)
        logger.debug("Initialized UsersProfileRepository")

    async def get_by_email(self, email: str, session: AsyncSession | None = None) -> UserProfileOrm | None:
        """Retrieve user profile by email."""
        if not email or not email.strip():
            return None
        stmt = select(UserProfileOrm).where(UserProfileOrm.email == email)
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()

    async def get_by_user_id(self, user_id: str, session: AsyncSession | None = None) -> UserProfileOrm | None:
        """Retrieve user profile by user ID."""
        if not user_id or not user_id.strip():
            return None
        stmt = select(UserProfileOrm).where(UserProfileOrm.user_id == user_id)
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()

    async def get_users_by_skill(self, skill: str, session: AsyncSession | None = None) -> List[UserProfileOrm]:
        """Get all users who have a specific skill."""
        if not skill or not skill.strip():
            return []
        
        stmt = select(UserProfileOrm).where(
            func.lower(UserProfileOrm.key_skills).ilike(f"%{skill.lower()}%")
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return list((await s.execute(stmt)).scalars().all())

    async def get_invited_users(self, inviter_user_id: str, session: AsyncSession | None = None) -> List[UserProfileOrm]:
        """Get all users invited by a specific user."""
        if not inviter_user_id or not inviter_user_id.strip():
            return []
        
        stmt = select(UserProfileOrm).where(
            UserProfileOrm.invited_by_user_id == inviter_user_id
        ).order_by(UserProfileOrm.created_at.desc())
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return list((await s.execute(stmt)).scalars().all())

    async def count_invited_users(self, inviter_user_id: str, session: AsyncSession | None = None) -> int:
        """Count how many users a specific user has invited."""
        if not inviter_user_id or not inviter_user_id.strip():
            return 0
        
        stmt = select(func.count()).select_from(UserProfileOrm).where(
            UserProfileOrm.invited_by_user_id == inviter_user_id
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar() or 0

    async def get_by_telegram_username(self, telegram_username: str, session: AsyncSession | None = None) -> UserProfileOrm | None:
        """Get user profile by Telegram username (case-insensitive)."""
        if not telegram_username or not telegram_username.strip():
            return None

        normalized_username = telegram_username.strip().lstrip("@").lower()
        stmt = select(UserProfileOrm).where(
            func.lower(UserProfileOrm.opportunity_delivery_channel.op("->>")("telegram_username")) == normalized_username
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            result = await s.execute(stmt)
            users = result.scalars().all()
            return users[0] if users else None

    async def get_chat_id_by_telegram_username(self, telegram_username: str, session: AsyncSession | None = None) -> int | None:
        """Get chat_id by Telegram username."""
        if not telegram_username or not telegram_username.strip():
            return None

        normalized_username = telegram_username.strip().lstrip("@").lower()
        stmt = select(UserProfileOrm).where(
            func.lower(UserProfileOrm.opportunity_delivery_channel.op("->>")("telegram_username")) == normalized_username
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            user = (await s.execute(stmt)).scalar_one_or_none()
            if user and isinstance(user.opportunity_delivery_channel, dict):
                return user.opportunity_delivery_channel.get("telegram_chat_id")
            return None

    async def update_chat_id_by_username(self, telegram_username: str, chat_id: int, session: AsyncSession | None = None) -> bool:
        """Update Telegram chat_id for a user by their username."""
        if not telegram_username or not telegram_username.strip():
            return False

        normalized_username = telegram_username.strip().lstrip("@").lower()
        stmt = select(UserProfileOrm).where(
            func.lower(UserProfileOrm.opportunity_delivery_channel.op("->>")("telegram_username")) == normalized_username
        ).with_for_update()

        try:
            async with AsyncExitStack() as stack:
                s = session or await stack.enter_async_context(get_db_session())
                user = (await s.execute(stmt)).scalar_one_or_none()
                if not user or not isinstance(user.opportunity_delivery_channel, dict):
                    return False

                channel = user.opportunity_delivery_channel
                channel["telegram_chat_id"] = chat_id
                channel["has_delivery_channel_connected_before"] = True
                setattr(user, 'opportunity_delivery_channel', channel)
                flag_modified(user, "opportunity_delivery_channel")
                
                if not cast(bool, user.onboarding_completed):
                    setattr(user, 'onboarding_completed', True)
                    setattr(user, 'onboarding_completed_at', utc_now())
                
                s.add(user)
                await s.flush()
                return True
        except Exception as e:
            logger.error(f"Error updating chat_id for username {telegram_username}: {e}", exc_info=True)
            return False

