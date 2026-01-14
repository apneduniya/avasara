from typing import List, Tuple, Literal, cast
import datetime
from contextlib import AsyncExitStack

from sqlalchemy import select, func, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.opportunity import OpportunityOrm
from app.repository.base import GenericRepository
from infra.postgres.session import get_db_session
from app.core.logging import logger
from app.service.opportunity.filter.deadline import get_deadline_range
from app.service.opportunity.filter.type import get_opportunity_types_for_category
from shared.utils.slug import generate_slug


class OpportunityRepository(GenericRepository[OpportunityOrm]):
    """
    Repository class for managing opportunity-related database operations.

    This repository provides methods to interact with opportunity data in the database,
    including retrieving opportunities by various identifiers and paginated queries.

    Use Cases:
    - Managing opportunity data and metadata
    - Supporting opportunity-related features
    """

    def __init__(self):
        super().__init__(OpportunityOrm)
        logger.debug("Initialized OpportunityRepository")

    async def save_multiple(self, entities: List[OpportunityOrm]) -> List[OpportunityOrm]:
        """
        Save a list of entities to the database.
        """
        return await super().save_multiple(entities)

    async def get_by_platform_name(self, platform_name: str, session: AsyncSession | None = None) -> List[OpportunityOrm]:
        """Retrieve an opportunity by platform name."""
        logger.debug(f"Searching for opportunity by platform name: {platform_name}")
        if not platform_name or not platform_name.strip():
            return []

        stmt = select(OpportunityOrm).where(OpportunityOrm.platform_name == platform_name)
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return list((await s.execute(stmt)).scalars().all())

    async def get_by_platform_name_and_platform_id(
        self, platform_name: str, platform_id: str, session: AsyncSession | None = None
    ) -> OpportunityOrm | None:
        """Retrieve an opportunity by platform name and platform ID."""
        logger.debug(f"Searching for platform: {platform_name}, platform_id: {platform_id}")
        if not platform_name or not platform_id:
            return None

        stmt = select(OpportunityOrm).where(
            OpportunityOrm.platform_name == platform_name,
            OpportunityOrm.platform_id == platform_id
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            result = await s.execute(stmt)
            opportunities = list(result.scalars().all())
            return opportunities[0] if opportunities else None

    async def get_by_slug(self, slug: str, session: AsyncSession | None = None) -> OpportunityOrm | None:
        """Retrieve an opportunity by slug."""
        logger.debug(f"Searching for opportunity by slug: {slug}")
        if not slug or not slug.strip():
            return None
        
        stmt = select(OpportunityOrm).where(OpportunityOrm.slug == slug)
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()
    
    async def get_by_generated_slug(self, requested_slug: str, limit: int = 200, session: AsyncSession | None = None) -> OpportunityOrm | None:
        """Find an opportunity by matching generated slug from title."""
        logger.info(f"Fallback: Searching for opportunity by generated slug: {requested_slug}")
        if not requested_slug or not requested_slug.strip():
            return None
        
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            # Try matching by generating slug from title for opportunities without slugs
            stmt = select(OpportunityOrm).where(or_(OpportunityOrm.slug.is_(None), OpportunityOrm.slug == "")).limit(limit)
            opportunities = list((await s.execute(stmt)).scalars().all())
            
            for opportunity in opportunities:
                if generate_slug(cast(str, opportunity.title)) == requested_slug:
                    if opportunity.slug is None:
                        setattr(opportunity, 'slug', requested_slug)
                        s.add(opportunity)
                        await s.flush()
                    return opportunity
            
            # Check all opportunities as second fallback
            stmt = select(OpportunityOrm).limit(limit)
            all_opportunities = list((await s.execute(stmt)).scalars().all())
            for opportunity in all_opportunities:
                if generate_slug(cast(str, opportunity.title)) == requested_slug:
                    if opportunity.slug is not None and cast(str, opportunity.slug) != requested_slug:
                        setattr(opportunity, 'slug', requested_slug)
                        s.add(opportunity)
                        await s.flush()
                    return opportunity
            return None

    async def get_opportunities_by_skills(
        self,
        skills: List[str],
        pageable,
        expired: bool = False,
        type_category: str | None = None,
        session: AsyncSession | None = None
    ) -> Tuple[List[OpportunityOrm], int]:
        """Get opportunities that match user skills with pagination."""
        if not skills:
            return [], 0

        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            skill_conditions = [OpportunityOrm.key_skills.contains(skill) for skill in skills]
            conditions = [or_(*skill_conditions)]
            
            now = datetime.datetime.now(datetime.timezone.utc)
            conditions.append(OpportunityOrm.deadline < now if expired else OpportunityOrm.deadline >= now)

            opportunity_types = get_opportunity_types_for_category(type_category)
            if opportunity_types:
                conditions.append(OpportunityOrm.opportunity_type.in_(opportunity_types))

            combined_condition = and_(*conditions)
            count_query = select(func.count()).select_from(OpportunityOrm).where(combined_condition)
            total_count = (await s.execute(count_query)).scalar() or 0

            opportunities = []
            if total_count > 0:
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

    async def get_active_opportunities_count(self, session: AsyncSession | None = None) -> int:
        """Get the total count of active opportunities."""
        stmt = select(func.count()).select_from(OpportunityOrm).where(OpportunityOrm.active == True)
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar() or 0

    async def get_opportunities_with_rewards(self, session: AsyncSession | None = None) -> List[Tuple[float, str]]:
        """Get all active opportunities with their reward amounts and currencies."""
        stmt = select(OpportunityOrm.reward_amount, OpportunityOrm.currency).where(
            OpportunityOrm.active == True,
            OpportunityOrm.reward_amount.isnot(None),
            OpportunityOrm.currency.isnot(None)
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            result = await s.execute(stmt)
            return [(row.reward_amount, row.currency) for row in result.all()]

    async def get_paged_items_with_filters(
        self,
        pageable,
        deadline_keyword: Literal['day', 'week', 'month', 'year'] | None = None,
        expired: bool = False,
        type_category: str | None = None,
        session: AsyncSession | None = None
    ) -> Tuple[List[OpportunityOrm], int]:
        """Retrieve a paginated list of opportunities with optional filters."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            conditions = []
            now = datetime.datetime.now(datetime.timezone.utc)
            if expired:
                conditions.append(OpportunityOrm.deadline < now)
            else:
                conditions.append(OpportunityOrm.deadline >= now)
                deadline_range = get_deadline_range(deadline_keyword)
                if deadline_range:
                    _, end = deadline_range
                    conditions.append(OpportunityOrm.deadline <= end)

            opportunity_types = get_opportunity_types_for_category(type_category)
            if opportunity_types:
                conditions.append(OpportunityOrm.opportunity_type.in_(opportunity_types))

            count_query = select(func.count()).select_from(OpportunityOrm)
            if conditions:
                count_query = count_query.where(and_(*conditions))
            total_count = (await s.execute(count_query)).scalar() or 0

            opportunities = []
            if total_count > 0:
                sort_column = getattr(OpportunityOrm, pageable.sort or 'created_at')
                query = select(OpportunityOrm).order_by(pageable.sql_sort(sort_column)).limit(pageable.size).offset(pageable.offset)
                if conditions:
                    query = query.where(and_(*conditions))
                opportunities = list((await s.execute(query)).scalars().all())
            return opportunities, total_count

    async def get_opportunities_by_skills_and_deadline(
        self,
        skills: List[str],
        pageable,
        deadline_keyword: Literal['day', 'week', 'month', 'year'] | None,
        expired: bool = False,
        type_category: str | None = None,
        session: AsyncSession | None = None
    ) -> Tuple[List[OpportunityOrm], int]:
        """Get opportunities that match user skills and optional deadline window."""
        if not skills:
            return [], 0

        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            skill_conditions = [OpportunityOrm.key_skills.contains(skill) for skill in skills]
            conditions = [or_(*skill_conditions)]
            
            now = datetime.datetime.now(datetime.timezone.utc)
            if expired:
                conditions.append(OpportunityOrm.deadline < now)
            else:
                conditions.append(OpportunityOrm.deadline >= now)
                deadline_range = get_deadline_range(deadline_keyword)
                if deadline_range:
                    _, end = deadline_range
                    conditions.append(OpportunityOrm.deadline <= end)

            opportunity_types = get_opportunity_types_for_category(type_category)
            if opportunity_types:
                conditions.append(OpportunityOrm.opportunity_type.in_(opportunity_types))

            combined_condition = and_(*conditions)
            count_query = select(func.count()).select_from(OpportunityOrm).where(combined_condition)
            total_count = (await s.execute(count_query)).scalar() or 0

            opportunities = []
            if total_count > 0:
                sort_column = getattr(OpportunityOrm, pageable.sort or 'created_at')
                query = select(OpportunityOrm).where(combined_condition).order_by(pageable.sql_sort(sort_column)).limit(pageable.size).offset(pageable.offset)
                opportunities = list((await s.execute(query)).scalars().all())
            return opportunities, total_count
