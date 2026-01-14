"""
Users profile repository for the ranker.
"""

import logging
from typing import List, Optional

from sqlalchemy import select

from shared.models.users_profile import UserProfileOrm
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class UsersProfileRepository:
    """Repository for user profile database operations."""
    
    async def get_users_by_skill(self, skill: str) -> List[UserProfileOrm]:
        """Get users that have a specific skill.
        
        Args:
            skill: The skill to search for
            
        Returns:
            List of matching user profiles
        """
        async with get_db_session() as session:
            # Skills are stored as comma-separated string or JSON array
            # Using ILIKE for case-insensitive matching
            skill_pattern = f"%{skill}%"
            stmt = select(UserProfileOrm).where(
                UserProfileOrm.key_skills.ilike(skill_pattern)
            )
            result = await session.execute(stmt)
            orm_objs = result.scalars().all()
            
            return list(orm_objs)
    
    async def get_by_user_id(self, user_id: str) -> Optional[UserProfileOrm]:
        """Get a user profile by user ID (auth ID).
        
        Args:
            user_id: The auth user ID
            
        Returns:
            UserProfileOrm if found, None otherwise
        """
        async with get_db_session() as session:
            stmt = select(UserProfileOrm).where(UserProfileOrm.user_id == user_id)
            result = await session.execute(stmt)
            orm_obj = result.scalar_one_or_none()
            
            if orm_obj:
                return orm_obj
            return None
    
    async def get_all_users(self) -> List[UserProfileOrm]:
        """Get all user profiles.
        
        Returns:
            List of all user profiles
        """
        async with get_db_session() as session:
            stmt = select(UserProfileOrm)
            result = await session.execute(stmt)
            orm_objs = result.scalars().all()
            
            return list(orm_objs)