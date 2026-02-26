"""
Opportunity repository for the ranker.
"""

import logging
from typing import Optional, List, Tuple
from contextlib import AsyncExitStack

from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.opportunity import OpportunityOrm
from shared.utils.deadline import deadline_not_expired_condition, deadline_expired_condition
from infra.postgres import get_db_session
from shared.constants.timestamp import utc_now

logger = logging.getLogger(__name__)


class OpportunityRepository:
    """Repository for opportunity database operations."""
    
    async def get_by_id(
        self, 
        opportunity_id: int, 
        session: AsyncSession | None = None
    ) -> Optional[OpportunityOrm]:
        """Get an opportunity by ID."""
        stmt = select(OpportunityOrm).where(OpportunityOrm.id == opportunity_id)
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()
    
    async def get_opportunities(
        self,
        pageable,
        expired: bool = False,
        session: AsyncSession | None = None
    ) -> Tuple[List[OpportunityOrm], int]:
        """Get opportunities with pagination."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            conditions = [OpportunityOrm.active == True]
            if not expired:
                conditions.append(deadline_not_expired_condition(OpportunityOrm))
            else:
                conditions.append(deadline_expired_condition(OpportunityOrm))
            
            combined_condition = and_(*conditions)
            
            # Get total count
            count_query = select(func.count()).select_from(OpportunityOrm).where(combined_condition)
            total_count = (await s.execute(count_query)).scalar() or 0
            
            opportunities = []
            if total_count > 0:
                # Build query with sorting
                sort_column = getattr(OpportunityOrm, pageable.sort or 'created_at')
                query = (
                    select(OpportunityOrm)
                    .where(combined_condition)
                    .order_by(pageable.sql_sort(sort_column))
                    .limit(pageable.size)
                    .offset(pageable.offset)
                )
                opportunities = list((await s.execute(query)).scalars().all())
            
            return opportunities, total_count
    
    async def get_opportunities_by_skills(
        self,
        skills: List[str],
        pageable,
        expired: bool = False,
        session: AsyncSession | None = None
    ) -> Tuple[List[OpportunityOrm], int]:
        """Get opportunities filtered by skills."""
        if not skills:
            return [], 0
        
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            # Build skill conditions
            skill_conditions = [OpportunityOrm.key_skills.contains(skill) for skill in skills]
            conditions = [or_(*skill_conditions), OpportunityOrm.active == True]
            if not expired:
                conditions.append(deadline_not_expired_condition(OpportunityOrm))
            else:
                conditions.append(deadline_expired_condition(OpportunityOrm))
            
            combined_condition = and_(*conditions)
            
            # Get total count
            count_query = select(func.count()).select_from(OpportunityOrm).where(combined_condition)
            total_count = (await s.execute(count_query)).scalar() or 0
            
            opportunities = []
            if total_count > 0:
                # Build query with sorting
                sort_column = getattr(OpportunityOrm, pageable.sort or 'created_at')
                query = (
                    select(OpportunityOrm)
                    .where(combined_condition)
                    .order_by(pageable.sql_sort(sort_column))
                    .limit(pageable.size)
                    .offset(pageable.offset)
                )
                opportunities = list((await s.execute(query)).scalars().all())
            
            return opportunities, total_count
    
    async def get_opportunities_for_trending_update(
        self,
        cutoff_time,
        session: AsyncSession | None = None
    ) -> List[OpportunityOrm]:
        """Get opportunities that need trending score updates."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            stmt = (
                select(OpportunityOrm)
                .where(
                    and_(
                        OpportunityOrm.created_at >= cutoff_time,
                        OpportunityOrm.active == True,
                        deadline_not_expired_condition(OpportunityOrm)
                    )
                )
                .order_by(OpportunityOrm.created_at.desc())
                .limit(1000)  # Limit to prevent memory issues
            )
            
            return list((await s.execute(stmt)).scalars().all())
    
    async def update_trending_score(
        self,
        opportunity_id: int,
        trending_score: float,
        session: AsyncSession | None = None
    ) -> bool:
        """Update trending score for an opportunity."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            try:
                stmt = select(OpportunityOrm).where(OpportunityOrm.id == opportunity_id)
                result = await s.execute(stmt)
                opportunity = result.scalar_one_or_none()
                
                if opportunity:
                    setattr(opportunity, "trending_score", trending_score)
                    setattr(opportunity, "trending_updated_at", utc_now())
                    await s.commit()
                    return True
                
                return False
                
            except Exception as e:
                logger.error(f"Error updating trending score: {e}")
                await s.rollback()
                return False
