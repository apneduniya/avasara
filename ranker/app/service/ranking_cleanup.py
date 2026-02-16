"""
Service for cleaning up orphaned ranking data.
"""

import logging
from sqlalchemy.ext.asyncio import AsyncSession

from app.repository.ranking import RankingRepository

logger = logging.getLogger(__name__)


class RankingCleanupService:
    """Service for cleaning up expired, archived, or deleted opportunity rankings."""
    
    def __init__(self):
        self.ranking_repo = RankingRepository()
    
    async def cleanup_orphaned_rankings(
        self,
        batch_size: int = 1000,
        session: AsyncSession | None = None
    ) -> int:
        """
        Clean up rankings for opportunities that are expired, archived, or deleted.
        
        Args:
            batch_size: Number of rankings to process per batch
            session: Optional database session
            
        Returns:
            Total number of ranking rows removed
        """
        try:
            total_removed = await self.ranking_repo.cleanup_orphaned_rankings(
                batch_size=batch_size,
                session=session
            )
            logger.info(f"Ranking cleanup completed: {total_removed} rows removed")
            return total_removed
        except Exception as e:
            logger.error(f"Error during ranking cleanup: {e}", exc_info=True)
            return 0
