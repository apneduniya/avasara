"""
User Bookmark Repository.

Handles persistence of user bookmarks.
"""

import logging
from typing import Optional

from sqlalchemy import select, and_

from shared.models.user_bookmark import UserBookmarkOrm
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class UserBookmarkRepository:
    """
    Repository for user bookmarks.
    """
    
    async def toggle_bookmark(
        self,
        user_id: str,
        opportunity_id: str
    ) -> bool:
        """
        Toggle a bookmark.
        
        If exists -> delete
        If nothing exists -> create
        
        Returns:
            True if bookmarked, False if removed
        """
        async with get_db_session() as session:
            stmt = select(UserBookmarkOrm).where(
                and_(
                    UserBookmarkOrm.user_id == user_id,
                    UserBookmarkOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                await session.delete(existing)
                await session.commit()
                logger.debug(f"Bookmark removed: {user_id} -> {opportunity_id}")
                return False
            else:
                bookmark = UserBookmarkOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id
                )
                session.add(bookmark)
                await session.commit()
                logger.debug(f"Bookmark created: {user_id} -> {opportunity_id}")
                return True

    async def get_bookmark(
        self,
        user_id: str,
        opportunity_id: str
    ) -> Optional[UserBookmarkOrm]:
        """Get bookmark for user and opportunity."""
        async with get_db_session() as session:
            stmt = select(UserBookmarkOrm).where(
                and_(
                    UserBookmarkOrm.user_id == user_id,
                    UserBookmarkOrm.opportunity_id == opportunity_id
                )
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
