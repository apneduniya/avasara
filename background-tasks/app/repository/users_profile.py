"""
User Profile Repository.

Handles database operations for user profiles.
"""

import logging
from typing import Optional, List, cast

from sqlalchemy import select

from shared.models.users_profile import UserProfileOrm
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class UserProfileNotFoundError(Exception):
    """Raised when a user profile is not found."""
    pass


class UsersProfileRepository:
    """
    Repository for user profile database operations.
    """
    
    async def get_by_user_id(self, user_id: str) -> Optional[UserProfileOrm]:
        """
        Get user profile by user ID.
        
        Args:
            user_id: User identifier
            
        Returns:
            User profile or None if not found
        """
        async with get_db_session() as session:
            stmt = select(UserProfileOrm).where(
                UserProfileOrm.user_id == user_id
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
    
    async def get_user_skills(self, user_id: str) -> List[str]:
        """
        Get user's key skills.
        
        Args:
            user_id: User identifier
            
        Returns:
            List of skill names (empty if profile not found)
        """
        profile = await self.get_by_user_id(user_id)
        if not profile or not cast(str, profile.key_skills):
            return []
        return cast(str, profile.key_skills).strip().split(",")
    
    async def get_preferred_currency(self, user_id: str) -> str:
        """
        Get user's preferred currency for reward display.
        
        Args:
            user_id: User identifier
            
        Returns:
            Currency code (defaults to 'USD')
        """
        profile = await self.get_by_user_id(user_id)
        if not profile or not cast(str, profile.preferred_currency):
            return "USD"
        return cast(str, profile.preferred_currency)
    
    async def get_users_with_skill(
        self,
        skill: str,
        limit: int = 100
    ) -> List[UserProfileOrm]:
        """
        Get all users who have a specific skill.
        
        Used by ranker service for opportunity matching.
        
        Args:
            skill: Skill name to match
            limit: Maximum results
            
        Returns:
            List of user profiles with the skill
        """
        async with get_db_session() as session:
            # Skills are stored as comma-separated string, use ILIKE for matching
            skill_pattern = f"%{skill.lower()}%"
            stmt = select(UserProfileOrm).where(
                UserProfileOrm.key_skills.ilike(skill_pattern)
            ).limit(limit)
            
            result = await session.execute(stmt)
            return list(result.scalars().all())
