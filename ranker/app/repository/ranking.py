"""
Repository for user ranking data access in ranker service.
"""

import logging
from typing import List, Optional
from sqlalchemy import select, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.user_rank_snapshot import UserRankSnapshot
from shared.models.user_opportunity_ranking import UserOpportunityRanking
from shared.models.opportunity import OpportunityOrm
from shared.utils.deadline import deadline_not_expired_condition
from infra.postgres.session import get_db_session
from shared.constants.timestamp import utc_now

logger = logging.getLogger(__name__)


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
        computed_at = utc_now()
        
        # Validate and filter out expired/archived/deleted opportunities
        valid_rankings = await self._filter_valid_opportunities(
            ranked_opportunities, session
        )
        
        if len(valid_rankings) < len(ranked_opportunities):
            filtered_count = len(ranked_opportunities) - len(valid_rankings)
            logger.debug(
                f"Filtered out {filtered_count} invalid opportunities "
                f"from ranking for user {user_id}"
            )
        
        # Delete existing rankings for this user
        await session.execute(
            delete(UserOpportunityRanking).where(
                UserOpportunityRanking.user_id == user_id
            )
        )
        
        # Insert new rankings
        ranking_objects = []
        for position, (opportunity_id, score) in enumerate(valid_rankings, 1):
            ranking_objects.append(UserOpportunityRanking(
                user_id=user_id,
                opportunity_id=opportunity_id,
                rank_position=position,
                score=score,
                computed_at=computed_at
            ))
        
        session.add_all(ranking_objects)
        
        # Update or create snapshot
        result = await session.execute(
            select(UserRankSnapshot).where(UserRankSnapshot.user_id == user_id)
        )
        snapshot = result.scalar_one_or_none()
        
        if snapshot:
            setattr(snapshot, "last_computed_at", computed_at)
            setattr(snapshot, "reason", reason)
            setattr(snapshot, "version", snapshot.version + 1)
        else:
            snapshot = UserRankSnapshot(
                user_id=user_id,
                last_computed_at=computed_at,
                reason=reason,
                version=1
            )
            session.add(snapshot)
        
        await session.commit()
    
    async def _filter_valid_opportunities(
        self,
        ranked_opportunities: List[tuple[int, float]],
        session: AsyncSession
    ) -> List[tuple[int, float]]:
        """Filter out expired, archived, or deleted opportunities."""
        if not ranked_opportunities:
            return []
        
        opportunity_ids = [opp_id for opp_id, _ in ranked_opportunities]
        stmt = select(OpportunityOrm.id).where(
            and_(
                OpportunityOrm.id.in_(opportunity_ids),
                OpportunityOrm.is_archived.is_not(True),
                deadline_not_expired_condition(OpportunityOrm)
            )
        )
        result = await session.execute(stmt)
        valid_ids = {row[0] for row in result}
        
        # Return only valid opportunities, maintaining order
        return [
            (opp_id, score) for opp_id, score in ranked_opportunities
            if opp_id in valid_ids
        ]
    
    async def cleanup_orphaned_rankings(
        self,
        batch_size: int = 1000,
        session: AsyncSession | None = None
    ) -> int:
        """Clean up rankings for expired, archived, or deleted opportunities."""
        from contextlib import AsyncExitStack
        
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            # Also check for opportunities that don't exist (deleted)
            all_ranking_opp_ids = (
                select(UserOpportunityRanking.opportunity_id)
                .distinct()
                .limit(batch_size)
            )
            
            # Get all opportunity IDs from rankings
            result = await s.execute(all_ranking_opp_ids)
            ranking_opp_ids = [row[0] for row in result]
            
            if not ranking_opp_ids:
                return 0
            
            # Check which opportunities exist and are valid (null deadline = open)
            valid_opps_query = (
                select(OpportunityOrm.id)
                .where(
                    and_(
                        OpportunityOrm.id.in_(ranking_opp_ids),
                        OpportunityOrm.is_archived.is_not(True),
                        deadline_not_expired_condition(OpportunityOrm)
                    )
                )
            )
            valid_result = await s.execute(valid_opps_query)
            valid_opp_ids = {row[0] for row in valid_result}
            
            # Find invalid opportunity IDs
            invalid_opp_ids = [
                opp_id for opp_id in ranking_opp_ids
                if opp_id not in valid_opp_ids
            ]
            
            if not invalid_opp_ids:
                return 0
            
            # Delete rankings for invalid opportunities
            delete_stmt = delete(UserOpportunityRanking).where(
                UserOpportunityRanking.opportunity_id.in_(invalid_opp_ids)
            )
            delete_result = await s.execute(delete_stmt)
            removed_count = delete_result.rowcount or 0
            
            if not session:
                await s.commit()
            
            logger.info(f"Cleaned up {removed_count} orphaned ranking rows")
            return removed_count
