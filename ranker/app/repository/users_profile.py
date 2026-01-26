"""
Users profile repository for the ranker.
"""

import logging
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.users_profile import UserProfileOrm
from shared.schemas.users_profile import UserProfileSchema
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class UsersProfileRepository:
    """Repository for user profile database operations."""
    
    async def get_users_by_skill(
        self, 
        skill: str, 
        session: AsyncSession | None = None
    ) -> List[UserProfileSchema]:
        """Get users that have a specific skill.
        
        Args:
            skill: The skill to search for
            session: Optional database session
            
        Returns:
            List of matching user profiles
        """
        if session is None:
            async with get_db_session() as session:
                return await self._get_users_by_skill_with_session(session, skill)
        else:
            return await self._get_users_by_skill_with_session(session, skill)
    
    async def _get_users_by_skill_with_session(
        self, 
        session: AsyncSession, 
        skill: str
    ) -> List[UserProfileSchema]:
        """Internal method to get users by skill with provided session."""
        # Skills are stored as comma-separated string or JSON array
        # Using ILIKE for case-insensitive matching
        skill_pattern = f"%{skill}%"
        stmt = select(UserProfileOrm).where(
            UserProfileOrm.key_skills.ilike(skill_pattern)
        )
        result = await session.execute(stmt)
        orm_objs = result.scalars().all()
        
        profiles = []
        for orm_obj in orm_objs:
            try:
                profiles.append(UserProfileSchema.from_orm_entity(orm_obj))
            except Exception as e:
                logger.warning(f"Error converting user profile {orm_obj.user_id} to schema: {e}")
                continue
        
        return profiles
    
    async def get_users_matching_any_skills(
        self,
        skills: List[str],
        session: AsyncSession | None = None
    ) -> List[UserProfileSchema]:
        """Get users that have any of the specified skills.

        Args:
            skills: List of skills to search for
            session: Optional database session

        Returns:
            List of matching user profiles
        """
        if session is None:
            async with get_db_session() as session:
                return await self._get_users_matching_any_skills_with_session(session, skills)
        else:
            return await self._get_users_matching_any_skills_with_session(session, skills)

    async def _get_users_matching_any_skills_with_session(
        self,
        session: AsyncSession,
        skills: List[str]
    ) -> List[UserProfileSchema]:
        """Internal method to get users matching any skills with provided session."""
        if not skills:
            return []

        # Normalize skills for matching
        normalized_skills = [s.lower().strip() for s in skills if s]

        # Build OR conditions for ILIKE matching
        from sqlalchemy import or_
        conditions = []
        for skill in normalized_skills:
            skill_pattern = f"%{skill}%"
            conditions.append(UserProfileOrm.key_skills.ilike(skill_pattern))

        stmt = select(UserProfileOrm).where(or_(*conditions))
        result = await session.execute(stmt)
        orm_objs = result.scalars().all()

        profiles = []
        for orm_obj in orm_objs:
            try:
                profiles.append(UserProfileSchema.from_orm_entity(orm_obj))
            except Exception as e:
                logger.warning(f"Error converting user profile {orm_obj.user_id} to schema: {e}")
                continue

        return profiles

    async def get_by_user_id(
        self,
        user_id: str,
        session: AsyncSession | None = None
    ) -> Optional[UserProfileSchema]:
        """Get a user profile by user ID (auth ID).

        Args:
            user_id: The auth user ID
            session: Optional database session

        Returns:
            UserProfileSchema if found, None otherwise
        """
        if session is None:
            async with get_db_session() as session:
                return await self._get_by_user_id_with_session(session, user_id)
        else:
            return await self._get_by_user_id_with_session(session, user_id)
    
    async def _get_by_user_id_with_session(
        self, 
        session: AsyncSession, 
        user_id: str
    ) -> Optional[UserProfileSchema]:
        """Internal method to get user by ID with provided session."""
        stmt = select(UserProfileOrm).where(UserProfileOrm.user_id == user_id)
        result = await session.execute(stmt)
        orm_obj = result.scalar_one_or_none()
        
        if orm_obj:
            return UserProfileSchema.from_orm_entity(orm_obj)
        return None