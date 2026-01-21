"""
Repository for user ranking data access in ranker service.
"""

from datetime import datetime
from typing import List, Optional
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.user_rank_snapshot import UserRankSnapshot
from shared.models.user_opportunity_ranking import UserOpportunityRanking
from infra.postgres.session import get_db_session


class RankingRepository:
    """Repository for ranking-related database operations in ranker service."""
    
    async def save_user_ranking(
        self,
        user_id: str,
        ranked_opportunities: List[tuple[int, float]],  # [(opportunity_id, score), ...]
        reason: str,
        session: AsyncSession | None = None
    ) -> None:
        """Save complete ranking for a user."""
        if session is None:
            async with get_db_session() as session:
                await self._save_ranking_with_session(
                    session, user_id, ranked_opportunities, reason
                )
        else:
            await self._save_ranking_with_session(
                session, user_id, ranked_opportunities, reason
            )
    
    async def _save_ranking_with_session(
        self,
        session: AsyncSession,
        user_id: str,
        ranked_opportunities: List[tuple[int, float]],
        reason: str
    ) -> None:
        """Internal method to save ranking with provided session."""
        user_id_int = int(user_id)
        computed_at = datetime.utcnow()
        
        # Delete existing rankings for this user
        await session.execute(
            delete(UserOpportunityRanking).where(
                UserOpportunityRanking.user_id == user_id_int
            )
        )
        
        # Insert new rankings
        ranking_objects = []
        for position, (opportunity_id, score) in enumerate(ranked_opportunities, 1):
            ranking_objects.append(UserOpportunityRanking(
                user_id=user_id_int,
                opportunity_id=opportunity_id,
                rank_position=position,
                score=score,
                computed_at=computed_at
            ))
        
        session.add_all(ranking_objects)
        
        # Update or create snapshot
        result = await session.execute(
            select(UserRankSnapshot).where(UserRankSnapshot.user_id == user_id_int)
        )
        snapshot = result.scalar_one_or_none()
        
        if snapshot:
            setattr(snapshot, "last_computed_at", computed_at)
            setattr(snapshot, "reason", reason)
            setattr(snapshot, "version", snapshot.version + 1)
        else:
            snapshot = UserRankSnapshot(
                user_id=user_id_int,
                last_computed_at=computed_at,
                reason=reason,
                version=1
            )
            session.add(snapshot)
        
        await session.commit()
