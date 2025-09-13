from typing import Optional

from sqlalchemy import select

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
            stmt = select(UserProfileOrm).where(UserProfileOrm.user_id == user_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()


