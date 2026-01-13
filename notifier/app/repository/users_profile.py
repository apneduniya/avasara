"""
Users profile repository for the notifier.
"""

import logging
from typing import Optional

from sqlalchemy import select

from shared.models.users_profile import UserProfileOrm
from shared.schemas.users_profile import UserProfileSchema
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class UsersProfileRepository:
    """Repository for user profile database operations."""
    
    async def get_by_user_id(self, user_id: str) -> Optional[UserProfileSchema]:
        """Get a user profile by user ID (auth ID).
        
        Args:
            user_id: The auth user ID
            
        Returns:
            UserProfileSchema if found, None otherwise
        """
        async with get_db_session() as session:
            stmt = select(UserProfileOrm).where(UserProfileOrm.user_id == user_id)
            result = await session.execute(stmt)
            orm_obj = result.scalar_one_or_none()
            
            if orm_obj:
                return UserProfileSchema.from_orm_entity(orm_obj)
            return None
