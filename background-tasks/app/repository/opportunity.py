"""
Opportunity Repository.

Handles database operations for opportunities.
"""

import logging
from typing import Optional, List, Set

from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload

from shared.models.opportunity import OpportunityOrm
from infra.postgres import get_db_session

logger = logging.getLogger(__name__)


class OpportunityRepository:
    """
    Repository for opportunity database operations.
    
    Provides specialized queries for:
    - Skill-based matching
    - Deadline filtering
    - Pagination
    """
    
    async def get_opportunities_by_skills(
        self,
        user_skills: List[str],
        limit: int = 100,
        include_expired: bool = False,
        type_category: Optional[str] = None
    ) -> List[OpportunityOrm]:
        """
        Get opportunities matching user skills.
        
        Uses ILIKE pattern matching since skills are stored as comma-separated text.
        
        Args:
            user_skills: List of user's key skills
            limit: Maximum results to return
            include_expired: Whether to include expired opportunities
            type_category: Optional filter by opportunity type
            
        Returns:
            List of matching opportunities
        """
        async with get_db_session() as session:
            # Build base query
            stmt = select(OpportunityOrm).where(
                OpportunityOrm.active == True
            )
            
            # Skill matching using ILIKE for comma-separated text field
            if user_skills:
                # Build OR conditions for each skill
                skill_conditions = []
                for skill in user_skills:
                    skill_pattern = f"%{skill.lower()}%"
                    skill_conditions.append(
                        func.lower(OpportunityOrm.key_skills).ilike(skill_pattern)
                    )
                if skill_conditions:
                    stmt = stmt.where(or_(*skill_conditions))
            
            # Exclude expired if requested
            if not include_expired:
                from datetime import datetime, timezone
                now = datetime.now(timezone.utc)
                stmt = stmt.where(
                    or_(
                        OpportunityOrm.deadline.is_(None),
                        OpportunityOrm.deadline > now
                    )
                )
            
            # Filter by type category
            if type_category:
                stmt = stmt.where(
                    OpportunityOrm.opportunity_type == type_category
                )
            
            # Order by relevance (featured first, then by creation date)
            stmt = stmt.order_by(
                OpportunityOrm.is_featured.desc(),
                OpportunityOrm.created_at.desc()
            ).limit(limit)
            
            result = await session.execute(stmt)
            return list(result.scalars().all())
    
    async def get_opportunity_by_id(
        self,
        opportunity_id: int
    ) -> Optional[OpportunityOrm]:
        """Get a single opportunity by ID."""
        async with get_db_session() as session:
            stmt = select(OpportunityOrm).where(
                OpportunityOrm.id == opportunity_id
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
    
    async def get_opportunities_by_ids(
        self,
        opportunity_ids: List[int]
    ) -> List[OpportunityOrm]:
        """Get multiple opportunities by IDs."""
        if not opportunity_ids:
            return []
            
        async with get_db_session() as session:
            stmt = select(OpportunityOrm).where(
                OpportunityOrm.id.in_(opportunity_ids)
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())
    
    async def get_trending_opportunities(
        self,
        limit: int = 25
    ) -> List[OpportunityOrm]:
        """
        Get trending opportunities (for cold start users).
        
        Trending = featured + recent + active
        """
        async with get_db_session() as session:
            from datetime import datetime, timezone
            now = datetime.now(timezone.utc)
            
            stmt = select(OpportunityOrm).where(
                and_(
                    OpportunityOrm.active == True,
                    or_(
                        OpportunityOrm.deadline.is_(None),
                        OpportunityOrm.deadline > now
                    )
                )
            ).order_by(
                OpportunityOrm.is_featured.desc(),
                OpportunityOrm.is_verified.desc(),
                OpportunityOrm.created_at.desc()
            ).limit(limit)
            
            result = await session.execute(stmt)
            return list(result.scalars().all())
