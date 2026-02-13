from typing import List, Tuple, Literal, cast
from contextlib import AsyncExitStack

from sqlalchemy import select, func, or_, and_, cast as sa_cast, String, BigInteger, update, case
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.opportunity import OpportunityOrm
from shared.models.user_bookmark import UserBookmarkOrm
from app.repository.base import GenericRepository
from infra.postgres.session import get_db_session
from app.core.logging import logger
from app.service.opportunity.filter.deadline import get_deadline_range
from app.service.opportunity.filter.type import get_opportunity_types_for_category
from shared.utils.slug import generate_slug
from shared.constants.timestamp import utc_now
from shared.models.core.pageable import PageRequestSchema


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

    async def increment_interaction_counts(
        self,
        opportunity_id: int,
        field: Literal["like_count", "view_count", "dislike_count", "click_count", "bookmark_count"],
        amount: int = 1,
        session: AsyncSession | None = None
    ) -> bool:
        """
        Atomically increment interaction counts for an opportunity.
        """
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            try:
                # Update both the specific field and the total interaction_count
                # Use func.greatest to ensure counts never drop below zero
                stmt = (
                    update(OpportunityOrm)
                    .where(OpportunityOrm.id == opportunity_id)
                    .values(
                        {
                            field: func.greatest(0, getattr(OpportunityOrm, field) + amount),
                            "interaction_count": func.greatest(0, OpportunityOrm.interaction_count + amount)
                        }
                    )
                )
                await s.execute(stmt)
                if not session:
                    await s.commit()
                else:
                    await s.flush()
                logger.debug(f"Incremented {field} for opportunity {opportunity_id} by {amount}")
                return True
            except Exception as e:
                logger.error(f"Error incrementing {field} for opportunity {opportunity_id}: {e}")
                if not session:
                    await s.rollback()
                return False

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

        stmt = select(OpportunityOrm).where(
            OpportunityOrm.platform_name == platform_name,
            OpportunityOrm.is_archived.is_not(True)
        )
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
            OpportunityOrm.platform_id == platform_id,
            OpportunityOrm.is_archived.is_not(True)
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
        
        stmt = select(OpportunityOrm).where(
            OpportunityOrm.slug == slug,
            OpportunityOrm.is_archived.is_not(True)
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()
    
    async def get_by_generated_slug(self, requested_slug: str, session: AsyncSession | None = None) -> OpportunityOrm | None:
        """
        Find an opportunity by matching generated slug from title.
        Uses a two-step approach for efficiency:
        1. Fast SQL search for potential matches based on title prefix
        2. Precise matching using generate_slug logic
        """
        if not requested_slug or not requested_slug.strip():
            return None
        
        # Extract first few words from slug to narrow down search in SQL
        # e.g. "solana-audit-subsidy" from "solana-audit-subsidy-program-..."
        slug_parts = requested_slug.split('-')
        prefix = slug_parts[0] if slug_parts else requested_slug
        if len(slug_parts) > 2:
            prefix = "-".join(slug_parts[:3])
        
        # Replace hyphens with spaces for title search
        search_term = prefix.replace('-', ' ')
        
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            # Search for opportunities with titles starting with our prefix
            # This is MUCH faster than fetching all opportunities
            stmt = select(OpportunityOrm).where(
                OpportunityOrm.title.ilike(f"%{search_term}%"),
                OpportunityOrm.is_archived.is_not(True)
            ).limit(100)
            opportunities = list((await s.execute(stmt)).scalars().all())
            
            for opportunity in opportunities:
                if generate_slug(cast(str, opportunity.title)) == requested_slug:
                    # Found a match! Save the slug for next time to make lookups instant
                    if opportunity.slug is None:
                        setattr(opportunity, 'slug', requested_slug)
                        s.add(opportunity)
                        try:
                            await s.flush()
                        except Exception:
                            pass # Ignore unique constraint or other flush errors
                    return opportunity
            
            return None

    async def get_by_ids(self, ids: List[int], session: AsyncSession | None = None) -> List[OpportunityOrm]:
        """Fetch multiple opportunities by their IDs in a single query."""
        if not ids:
            return []
        
        stmt = select(OpportunityOrm).where(
            OpportunityOrm.id.in_(ids),
            OpportunityOrm.is_archived.is_not(True)
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return list((await s.execute(stmt)).scalars().all())

    async def get_opportunities_by_skills(
        self,
        skills: List[str],
        pageable: PageRequestSchema,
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
            
            now = utc_now()
            conditions.append(OpportunityOrm.deadline < now if expired else OpportunityOrm.deadline >= now)
            conditions.append(OpportunityOrm.is_archived.is_not(True))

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
        stmt = select(func.count()).select_from(OpportunityOrm).where(
            OpportunityOrm.active == True,
            OpportunityOrm.is_archived.is_not(True)
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar() or 0

    async def get_opportunities_with_rewards(self, session: AsyncSession | None = None) -> List[Tuple[float, str]]:
        """Get all active opportunities with their reward amounts and currencies."""
        stmt = select(OpportunityOrm.reward_amount, OpportunityOrm.currency).where(
            OpportunityOrm.active == True,
            OpportunityOrm.is_archived.is_not(True),
            OpportunityOrm.reward_amount.isnot(None),
            OpportunityOrm.currency.isnot(None)
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            result = await s.execute(stmt)
            return [(row.reward_amount, row.currency) for row in result.all()]

    async def get_paged_items_with_filters(
        self,
        pageable: PageRequestSchema,
        deadline_keyword: Literal['day', 'week', 'month', 'year'] | None = None,
        expired: bool = False,
        type_category: str | None = None,
        session: AsyncSession | None = None
    ) -> Tuple[List[OpportunityOrm], int]:
        """Retrieve a paginated list of opportunities with filters."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            # Build conditions
            conditions = []
            now = utc_now()
            
            if expired:
                conditions.append(OpportunityOrm.deadline < now)
            else:
                conditions.append(OpportunityOrm.deadline >= now)
                if range_dt := get_deadline_range(deadline_keyword):
                    conditions.append(OpportunityOrm.deadline <= range_dt[1])

            if types := get_opportunity_types_for_category(type_category):
                conditions.append(OpportunityOrm.opportunity_type.in_(types))
            
            conditions.append(OpportunityOrm.is_archived.is_not(True))

            # Count query
            count_stmt = select(func.count()).select_from(OpportunityOrm)
            if conditions: count_stmt = count_stmt.where(and_(*conditions))
            total_count = (await s.execute(count_stmt)).scalar() or 0

            # Data query
            opportunities = []
            if total_count > 0:
                sort_col = getattr(OpportunityOrm, pageable.sort or 'created_at')
                stmt = select(OpportunityOrm).order_by(pageable.sql_sort(sort_col)).limit(pageable.size).offset(pageable.offset)
                if conditions: stmt = stmt.where(and_(*conditions))
                opportunities = list((await s.execute(stmt)).scalars().all())
                
            return opportunities, total_count

    async def get_opportunities_by_skills_and_deadline(
        self,
        skills: List[str],
        pageable: PageRequestSchema,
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
            
            now = utc_now()
            if expired:
                conditions.append(OpportunityOrm.deadline < now)
            else:
                conditions.append(OpportunityOrm.deadline >= now)
                deadline_range = get_deadline_range(deadline_keyword)
                if deadline_range:
                    _, end = deadline_range
                    conditions.append(OpportunityOrm.deadline <= end)

            conditions.append(OpportunityOrm.is_archived.is_not(True))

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
            
    async def get_bookmarked_opportunities(
        self,
        user_id: str,
        pageable: PageRequestSchema,
        expired: bool | None = None,
        session: AsyncSession | None = None
    ) -> Tuple[List[OpportunityOrm], int]:
        """Fetch opportunities bookmarked by a specific user with pagination."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            conditions = [
                UserBookmarkOrm.user_id == user_id
            ]
            
            now = utc_now()
            if expired is not None:
                if expired:
                    conditions.append(OpportunityOrm.deadline < now)
                else:
                    conditions.append(OpportunityOrm.deadline >= now)
            
            conditions.append(OpportunityOrm.is_archived.is_not(True))

            # Combined query with join
            stmt = (
                select(OpportunityOrm)
                .join(
                    UserBookmarkOrm, 
                    OpportunityOrm.id == sa_cast(UserBookmarkOrm.opportunity_id, BigInteger)
                )
                .where(and_(*conditions))
            )
            
            # Count query
            count_stmt = select(func.count()).select_from(UserBookmarkOrm).where(
                UserBookmarkOrm.user_id == user_id
            )
            # If we have opportunity filters (like expired), we need the join in count too
            if expired is not None:
                count_stmt = (
                    select(func.count())
                    .select_from(OpportunityOrm)
                    .join(
                        UserBookmarkOrm, 
                        OpportunityOrm.id == sa_cast(UserBookmarkOrm.opportunity_id, BigInteger)
                    )
                    .where(and_(*conditions))
                )
            
            total_count = (await s.execute(count_stmt)).scalar() or 0
            
            opportunities = []
            if total_count > 0:
                sort_col = getattr(OpportunityOrm, pageable.sort or 'created_at')
                # Sort by interaction creation time by default to show most recently bookmarked first
                if not pageable.sort:
                    stmt = stmt.order_by(UserBookmarkOrm.created_at.desc())
                else:
                    stmt = stmt.order_by(pageable.sql_sort(sort_col))
                
                stmt = stmt.limit(pageable.size).offset(pageable.offset)
                opportunities = list((await s.execute(stmt)).scalars().all())
                
            return opportunities, total_count

    async def search_paged_items(
        self,
        pageable: PageRequestSchema,
        query: str | None = None,
        location: str | None = None,
        remote_only: bool = False,
        min_reward: float | None = None,
        max_reward: float | None = None,
        skills: List[str] | None = None,
        type_category: str | None = None,
        deadline_keyword: Literal['day', 'week', 'month', 'year'] | None = None,
        expired: bool = False,
        sort_by: Literal['relevance', 'trending', 'newest', 'deadline'] = "relevance",
        session: AsyncSession | None = None
    ) -> Tuple[List[OpportunityOrm], int]:
        """
        Advanced search for opportunities with optimized PostgreSQL logic.
        Combines text search, filtering, and multi-signal ranking.
        """
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            
            conditions = []
            now = utc_now()
            
            # 1. Base Filters
            conditions.append(OpportunityOrm.is_archived.is_not(True))
            
            if expired:
                conditions.append(OpportunityOrm.deadline < now)
            else:
                conditions.append(OpportunityOrm.deadline >= now)
                if range_dt := get_deadline_range(deadline_keyword):
                    conditions.append(OpportunityOrm.deadline <= range_dt[1])

            if types := get_opportunity_types_for_category(type_category):
                conditions.append(OpportunityOrm.opportunity_type.in_(types))

            # 2. Advanced Filters
            if location:
                conditions.append(OpportunityOrm.location.ilike(f"%{location}%"))
            
            if remote_only:
                conditions.append(or_(
                    OpportunityOrm.location.ilike("%remote%"),
                    OpportunityOrm.location.is_(None)
                ))

            if min_reward is not None:
                conditions.append(OpportunityOrm.reward_amount >= min_reward)
            
            if max_reward is not None:
                conditions.append(OpportunityOrm.reward_amount <= max_reward)

            if skills:
                skill_conditions = [OpportunityOrm.key_skills.ilike(f"%{skill}%") for skill in skills]
                conditions.append(or_(*skill_conditions))

            # 3. Text Search Logic
            search_rank = None
            if query and query.strip():
                # For PostgreSQL, we combine title/description/company for search
                # Using simple ilike for broad matching if no FTS index is guaranteed, 
                # but adding a relevance rank simulation
                q = f"%{query.strip()}%"
                conditions.append(or_(
                    OpportunityOrm.title.ilike(q),
                    OpportunityOrm.description.ilike(q),
                    OpportunityOrm.company_name.ilike(q),
                    OpportunityOrm.key_skills.ilike(q)
                ))
                
                # Simple relevance booster: title match is better than description
                search_rank = case(
                    (OpportunityOrm.title.ilike(q), 10),
                    (OpportunityOrm.company_name.ilike(q), 5),
                    else_=1
                )

            # 4. Sorting & Ranking Logic
            # Optimization: Use trending_score as a foundation for "relevance"
            
            combined_conditions = and_(*conditions)
            
            # Count
            count_stmt = select(func.count()).select_from(OpportunityOrm).where(combined_conditions)
            total_count = (await s.execute(count_stmt)).scalar() or 0
            
            opportunities = []
            if total_count > 0:
                stmt = select(OpportunityOrm).where(combined_conditions)
                
                if sort_by == "relevance":
                    # Best searchable logic: combine trending_score with search rank if available
                    rank_score = OpportunityOrm.trending_score
                    if search_rank is not None:
                        rank_score = (rank_score * 0.3) + (search_rank * 0.7)
                    stmt = stmt.order_by(rank_score.desc(), OpportunityOrm.created_at.desc())
                elif sort_by == "trending":
                    stmt = stmt.order_by(OpportunityOrm.trending_score.desc(), OpportunityOrm.created_at.desc())
                elif sort_by == "newest":
                    stmt = stmt.order_by(OpportunityOrm.created_at.desc())
                elif sort_by == "deadline":
                    stmt = stmt.order_by(OpportunityOrm.deadline.asc())
                else:
                    # Default to created_at
                    sort_col = getattr(OpportunityOrm, pageable.sort or 'created_at')
                    stmt = stmt.order_by(pageable.sql_sort(sort_col))
                
                stmt = stmt.limit(pageable.size).offset(pageable.offset)
                opportunities = list((await s.execute(stmt)).scalars().all())
                
            return opportunities, total_count
