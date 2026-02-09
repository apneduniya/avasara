"""
Repository for user bookmarks.
"""

from typing import List, Set
from contextlib import AsyncExitStack

from sqlalchemy import select, and_, delete
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.user_bookmark import UserBookmarkOrm
from app.repository.base import GenericRepository
from infra.postgres.session import get_db_session
from app.core.logging import logger


class UserBookmarkRepository(GenericRepository[UserBookmarkOrm]):
    """Repository for user bookmarks."""
    
    def __init__(self):
        super().__init__(UserBookmarkOrm)
        logger.debug("Initialized UserBookmarkRepository")
    
    async def get_bookmark(
        self,
        user_id: str,
        opportunity_id: str,
        session: AsyncSession | None = None
    ) -> UserBookmarkOrm | None:
        """Get bookmark for user and opportunity."""
        stmt = select(UserBookmarkOrm).where(
            and_(
                UserBookmarkOrm.user_id == user_id,
                UserBookmarkOrm.opportunity_id == opportunity_id
            )
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()
    
    async def toggle_bookmark(
        self,
        user_id: str,
        opportunity_id: str,
        session: AsyncSession | None = None
    ) -> bool:
        """
        Toggle bookmark: if it exists delete; else create.
        Returns True if bookmarked, False if removed.
        """
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            stmt = select(UserBookmarkOrm).where(
                and_(
                    UserBookmarkOrm.user_id == user_id,
                    UserBookmarkOrm.opportunity_id == opportunity_id
                )
            ).with_for_update()
            
            result = await s.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                await s.delete(existing)
                await s.flush()
                return False
            else:
                bookmark = UserBookmarkOrm(
                    user_id=user_id,
                    opportunity_id=opportunity_id
                )
                s.add(bookmark)
                await s.flush()
                return True

    async def get_user_bookmarks(
        self,
        user_id: str,
        opportunity_ids: List[str] | None = None,
        session: AsyncSession | None = None
    ) -> Set[str]:
        """Get set of opportunity IDs that the user has bookmarked."""
        stmt = select(UserBookmarkOrm.opportunity_id).where(
            UserBookmarkOrm.user_id == user_id
        )
        if opportunity_ids:
            stmt = stmt.where(UserBookmarkOrm.opportunity_id.in_(opportunity_ids))
        
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return set((await s.execute(stmt)).scalars().all())
