from typing import List, Optional, Tuple, Literal, cast
import datetime
import time

from sqlalchemy import select, func, or_, and_

from shared.models.opportunity import OpportunityOrm
from repository.base import GenericRepository
from infra.postgres.session import get_db_session
from core.logging import logger
from service.opportunity.filter.deadline import get_deadline_range
from service.opportunity.filter.type import get_opportunity_types_for_category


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

    async def get_by_platform_name(self, platform_name: str) -> List[OpportunityOrm]:
        """
        Retrieve an opportunity by platform name.

        Args:
            platform_name (str): The name of the platform to search for

        Returns:
            OpportunityOrm: The opportunity record if found, None otherwise
        """
        logger.debug(
            f"Searching for opportunity by platform name: {platform_name}")

        if not platform_name or not platform_name.strip():
            logger.warning(
                "Empty platform name provided to get_by_platform_name")
            return []

        async with get_db_session() as session:
            try:
                stmt = select(OpportunityOrm).where(
                    OpportunityOrm.platform_name == platform_name)
                result = await session.execute(stmt)
                opportunities = list(result.scalars().all())

                if opportunities:
                    logger.debug(
                        f"Found opportunity for platform: {platform_name}")
                    return opportunities
                else:
                    logger.debug(
                        f"No opportunity found for platform: {platform_name}")
                    return []
            except Exception as e:
                logger.error(
                    f"Error retrieving opportunity by platform name {platform_name}: {e}", exc_info=True)
                raise

    async def get_by_platform_name_and_platform_id(self, platform_name: str, platform_id: str) -> Optional[OpportunityOrm]:
        """
        Retrieve an opportunity by platform name and platform ID.

        Args:
            platform_name (str): The name of the platform to search for
            platform_id (str): The ID of the opportunity on the platform

        Returns:
            OpportunityOrm: The opportunity record if found, None otherwise
        """
        logger.debug(
            f"Searching for opportunity by platform name: {platform_name} and platform_id: {platform_id}")

        if not platform_name or not platform_name.strip():
            logger.warning(
                "Empty platform name provided to get_by_platform_name_and_platform_id")
            return None

        if not platform_id or not platform_id.strip():
            logger.warning(
                "Empty platform_id provided to get_by_platform_name_and_platform_id")
            return None

        async with get_db_session() as session:
            try:
                stmt = select(OpportunityOrm).where(
                    OpportunityOrm.platform_name == platform_name,
                    OpportunityOrm.platform_id == platform_id
                )
                result = await session.execute(stmt)
                opportunities = list(result.scalars().all())

                if opportunities:
                    # If multiple opportunities found, log warning and return the first one
                    if len(opportunities) > 1:
                        duplicate_ids = [str(opp.id) for opp in opportunities]
                        logger.warning(
                            f"Multiple opportunities found for platform: {platform_name}, platform_id: {platform_id}. Database IDs: {duplicate_ids}. Returning the first one.")

                    opportunity = opportunities[0]
                    logger.debug(
                        f"Found opportunity for platform: {platform_name}, platform_id: {platform_id}")
                    return opportunity
                else:
                    logger.debug(
                        f"No opportunity found for platform: {platform_name}, platform_id: {platform_id}")
                    return None
            except Exception as e:
                logger.error(
                    f"Error retrieving opportunity by platform {platform_name} and platform_id {platform_id}: {e}", exc_info=True)
                raise

    async def get_by_slug(self, slug: str) -> Optional[OpportunityOrm]:
        """
        Retrieve an opportunity by slug.
        
        Args:
            slug: The SEO-friendly slug
            
        Returns:
            OpportunityOrm: The opportunity record if found, None otherwise
        """
        logger.debug(f"Searching for opportunity by slug: {slug}")
        
        if not slug or not slug.strip():
            logger.warning("Empty slug provided to get_by_slug")
            return None
        
        async with get_db_session() as session:
            try:
                stmt = select(OpportunityOrm).where(OpportunityOrm.slug == slug)
                result = await session.execute(stmt)
                opportunity = result.scalar_one_or_none()
                
                if opportunity:
                    logger.debug(f"Found opportunity with slug: {slug}")
                else:
                    logger.debug(f"No opportunity found with slug: {slug}")
                
                return opportunity
            except Exception as e:
                logger.error(f"Error retrieving opportunity by slug {slug}: {e}", exc_info=True)
                raise
    
    async def get_by_generated_slug(self, requested_slug: str, limit: int = 200) -> Optional[OpportunityOrm]:
        """
        Find an opportunity by matching generated slug from title.
        This is a fallback for opportunities that don't have slugs set or have mismatched slugs.
        
        Args:
            requested_slug: The slug to match against
            limit: Maximum number of opportunities to check (for performance)
            
        Returns:
            OpportunityOrm: The opportunity record if found, None otherwise
        """
        logger.info(f"Fallback: Searching for opportunity by generated slug: {requested_slug}")
        
        if not requested_slug or not requested_slug.strip():
            return None
        
        from utils.slug import generate_slug
        
        async with get_db_session() as session:
            try:
                # First, try opportunities without slugs (most likely to match)
                stmt_no_slug = select(OpportunityOrm).where(
                    or_(
                        OpportunityOrm.slug.is_(None),
                        OpportunityOrm.slug == ""
                    )
                ).limit(limit)
                result = await session.execute(stmt_no_slug)
                opportunities = list(result.scalars().all())
                
                logger.debug(f"Checking {len(opportunities)} opportunities without slugs")
                
                # Try to match by generating slug from title
                for opportunity in opportunities:
                    title = cast(str, opportunity.title)
                    generated_slug = generate_slug(title)
                    logger.debug(f"Generated slug '{generated_slug}' from title '{title}'")
                    if generated_slug == requested_slug:
                        logger.info(f"Found opportunity by generated slug match: {title} (ID: {opportunity.id})")
                        # Update the slug for future lookups
                        current_slug = cast(str | None, opportunity.slug)
                        if not current_slug:
                            setattr(opportunity, 'slug', generated_slug)
                            session.add(opportunity)
                            await session.flush()
                            await session.commit()
                            logger.info(f"Updated opportunity {opportunity.id} with slug: {generated_slug}")
                        return opportunity
                
                # If not found, also check opportunities with slugs that don't match
                # This handles cases where slug was generated differently
                checked_ids = {opp.id for opp in opportunities}
                logger.debug(f"Checking opportunities with existing slugs for partial match")
                stmt_with_slug = select(OpportunityOrm).limit(limit)
                result = await session.execute(stmt_with_slug)
                all_opportunities = list(result.scalars().all())
                
                for opportunity in all_opportunities:
                    # Skip if we already checked this one
                    if opportunity.id in checked_ids:
                        continue
                    
                    title = cast(str, opportunity.title)
                    generated_slug = generate_slug(title)
                    if generated_slug == requested_slug:
                        logger.info(f"Found opportunity by generated slug match (had different slug): {title} (ID: {opportunity.id})")
                        # Update slug if it's different
                        current_slug = cast(str | None, opportunity.slug)
                        if current_slug != generated_slug:
                            setattr(opportunity, 'slug', generated_slug)
                            session.add(opportunity)
                            await session.flush()
                            await session.commit()
                            logger.info(f"Updated opportunity {opportunity.id} slug from '{opportunity.slug}' to '{generated_slug}'")
                        return opportunity
                
                logger.warning(f"No opportunity found with generated slug: {requested_slug} (checked {len(opportunities)} opportunities without slugs)")
                return None
            except Exception as e:
                logger.error(f"Error retrieving opportunity by generated slug {requested_slug}: {e}", exc_info=True)
                raise
    
    async def get_by_platform_name_and_multiple_platform_ids(
        self,
        platform_name: str,
        platform_ids: List[str]
    ) -> List[OpportunityOrm]:
        """
        Retrieve opportunities by platform name and multiple platform IDs.

        Args:
            platform_name (str): The name of the platform to search for
            platform_ids (List[str]): The IDs of the opportunities on the platform

        Returns:
            List[OpportunityOrm]: List of matching opportunities (empty list if none found)
        """
        logger.debug(
            f"Searching for opportunities by platform name: {platform_name} "
            f"and {len(platform_ids) if platform_ids else 0} platform IDs"
        )

        # Validate platform_name
        if not platform_name or not platform_name.strip():
            logger.warning("Empty platform name provided")
            return []

        # Validate platform_ids (check if list is empty or all items are empty strings)
        if not platform_ids or not any(pid.strip() for pid in platform_ids if isinstance(pid, str)):
            logger.warning("Empty or invalid platform_ids provided")
            return []

        async with get_db_session() as session:
            try:
                stmt = select(OpportunityOrm).where(
                    OpportunityOrm.platform_name == platform_name,
                    OpportunityOrm.platform_id.in_(platform_ids)
                )
                result = await session.execute(stmt)
                opportunities = list(result.scalars().all())

                logger.debug(f"Found {len(opportunities)} opportunities")
                return opportunities

            except Exception as e:
                logger.error(
                    f"Error retrieving opportunities by platform name: {platform_name} "
                    f"and platform IDs: {e}",
                    exc_info=True
                )
                raise

    async def get_opportunities_by_skills(
        self,
        skills: List[str],
        pageable,
        expired: bool = False,
        type_category: Optional[str] = None,
    ) -> Tuple[List[OpportunityOrm], int]:
        """
        Get opportunities that match user skills with pagination.

        Args:
            skills (List[str]): List of user's key skills
            pageable: Pagination parameters
            expired: If True, return only expired opportunities
            type_category: Optional category filter: 'bounties', 'projects', 'grants', 'events'

        Returns:
            Tuple[List[OpportunityOrm], int]: Tuple of opportunities and total count
        """
        logger.debug(
            f"Searching for opportunities matching skills: {skills}, "
            f"type_category: {type_category}, expired: {expired}"
        )

        if not skills:
            logger.warning("No user skills provided")
            return [], 0

        async with get_db_session() as session:
            try:
                # Match opportunities where any of the skills in the list are present in key_skills
                skill_conditions = [OpportunityOrm.key_skills.contains(
                    skill) for skill in skills]
                base_condition = or_(*skill_conditions)

                conditions = [base_condition]

                # Live vs expired filter
                now = datetime.datetime.now(datetime.timezone.utc)
                if expired:
                    conditions.append(OpportunityOrm.deadline < now)
                else:
                    conditions.append(OpportunityOrm.deadline >= now)

                # Optional type category filter
                opportunity_types = get_opportunity_types_for_category(
                    type_category)
                if opportunity_types:
                    conditions.append(
                        OpportunityOrm.opportunity_type.in_(opportunity_types))

                combined_condition = and_(*conditions)

                # Get total count of matching opportunities
                count_query = select(func.count()).select_from(OpportunityOrm).where(
                    combined_condition
                )
                total_count = (await session.execute(count_query)).scalar()

                opportunities: List[OpportunityOrm] = []
                if total_count and total_count > 0:
                    # Get paginated results
                    sort_column = getattr(OpportunityOrm, pageable.sort or 'created_at')
                    query = (
                        select(OpportunityOrm)
                        .where(combined_condition)
                        .order_by(pageable.sql_sort(sort_column))
                        .limit(pageable.size)
                        .offset(pageable.offset)
                    )

                    result = await session.execute(query)
                    opportunities = list(result.scalars().all())

                logger.debug(
                    f"Found {len(opportunities)} opportunities matching user skills out of {total_count} total")
                return opportunities, total_count or 0

            except Exception as e:
                logger.error(
                    f"Error retrieving opportunities by skills {skills}: {e}", exc_info=True)
                raise

    async def get_active_opportunities_count(self) -> int:
        """
        Get the total count of active opportunities.

        Returns:
            int: Total count of active opportunities
        """
        logger.debug("Getting count of active opportunities")

        async with get_db_session() as session:
            try:
                count_query = select(func.count()).select_from(OpportunityOrm).where(
                    OpportunityOrm.active == True
                )
                total_count = (await session.execute(count_query)).scalar() or 0

                logger.debug(f"Found {total_count} active opportunities")
                return total_count
            except Exception as e:
                logger.error(
                    f"Error getting active opportunities count: {e}", exc_info=True)
                raise

    async def get_opportunities_with_rewards(self) -> List[Tuple[float, str]]:
        """
        Get all active opportunities with their reward amounts and currencies.

        Returns:
            List[Tuple[float, str]]: List of tuples containing (reward_amount, currency)
                                    Only includes opportunities with non-null reward_amount and currency
        """
        logger.debug("Getting opportunities with reward amounts")

        async with get_db_session() as session:
            try:
                stmt = select(OpportunityOrm.reward_amount, OpportunityOrm.currency).where(
                    OpportunityOrm.active == True,
                    OpportunityOrm.reward_amount.isnot(None),
                    OpportunityOrm.currency.isnot(None)
                )
                result = await session.execute(stmt)
                opportunities = result.all()

                # Filter out None values and return as list of tuples
                rewards = [(row.reward_amount, row.currency) for row in opportunities
                           if row.reward_amount is not None and row.currency is not None]

                logger.debug(
                    f"Found {len(rewards)} opportunities with reward amounts")
                return rewards
            except Exception as e:
                logger.error(
                    f"Error getting opportunities with rewards: {e}", exc_info=True)
                raise

    async def get_paged_items_with_deadline(
        self,
        pageable,
        deadline_keyword: Optional[Literal['day', 'week', 'month', 'year']] = None,
        expired: bool = False,
    ) -> Tuple[List[OpportunityOrm], int]:
        """
        Retrieve a paginated list of opportunities optionally filtered by an upcoming
        deadline window like 'day', 'week', 'month', 'year'.

        This keeps pagination logic consistent with GenericRepository.get_paged_items
        while allowing more expressive filtering for opportunities.
        """
        async with get_db_session() as session:
            try:
                conditions = []

                # Base live/expired filter
                now = datetime.datetime.now(datetime.timezone.utc)
                if expired:
                    conditions.append(OpportunityOrm.deadline < now)
                    if deadline_keyword:
                        logger.warning(
                            "get_paged_items_with_deadline: 'expired=True' used together with "
                            "deadline filter; ignoring deadline filter as it only applies to "
                            "upcoming windows."
                        )
                else:
                    conditions.append(OpportunityOrm.deadline >= now)

                    # Optional upcoming window for live opportunities
                    deadline_range = get_deadline_range(deadline_keyword)
                    if deadline_range:
                        _, end = deadline_range
                        conditions.append(OpportunityOrm.deadline <= end)

                # Base query and count
                count_query = select(func.count()).select_from(OpportunityOrm)
                if conditions:
                    count_query = count_query.where(and_(*conditions))

                total_count = (await session.execute(count_query)).scalar() or 0

                opportunities: List[OpportunityOrm] = []
                if total_count and total_count > 0:
                    sort_column = getattr(OpportunityOrm, pageable.sort or 'created_at')

                    query = (
                        select(OpportunityOrm)
                        .order_by(pageable.sql_sort(sort_column))
                        .limit(pageable.size)
                        .offset(pageable.offset)
                    )

                    if conditions:
                        query = query.where(and_(*conditions))

                    result = await session.execute(query)
                    opportunities = list(result.scalars().all())

                logger.debug(
                    f"Found {len(opportunities)} opportunities for deadline filter '{deadline_keyword}' "
                    f"out of {total_count} total"
                )
                return opportunities, total_count or 0

            except Exception as e:
                logger.error(
                    f"Error retrieving paged opportunities with deadline filter '{deadline_keyword}': {e}",
                    exc_info=True,
                )
                raise

    async def get_paged_items_with_filters(
        self,
        pageable,
        deadline_keyword: Optional[Literal['day', 'week', 'month', 'year']] = None,
        expired: bool = False,
        type_category: Optional[str] = None,
    ) -> Tuple[List[OpportunityOrm], int]:
        """
        Retrieve a paginated list of opportunities with optional filters (deadline, expired, type).
        
        This method supports filtering by deadline window, expired status, and opportunity type category.
        """
        async with get_db_session() as session:
            try:
                conditions = []

                # Base live/expired filter
                now = datetime.datetime.now(datetime.timezone.utc)
                if expired:
                    conditions.append(OpportunityOrm.deadline < now)
                    if deadline_keyword:
                        logger.warning(
                            "get_paged_items_with_filters: 'expired=True' used together with "
                            "deadline filter; ignoring deadline filter as it only applies to "
                            "upcoming windows."
                        )
                else:
                    conditions.append(OpportunityOrm.deadline >= now)

                    # Optional upcoming window for live opportunities
                    deadline_range = get_deadline_range(deadline_keyword)
                    if deadline_range:
                        _, end = deadline_range
                        conditions.append(OpportunityOrm.deadline <= end)

                # Optional type category filter
                opportunity_types = get_opportunity_types_for_category(type_category)
                if opportunity_types:
                    conditions.append(OpportunityOrm.opportunity_type.in_(opportunity_types))

                # Base query and count
                count_start = time.time()
                count_query = select(func.count()).select_from(OpportunityOrm)
                if conditions:
                    count_query = count_query.where(and_(*conditions))

                total_count = (await session.execute(count_query)).scalar() or 0
                count_time = time.time() - count_start

                opportunities: List[OpportunityOrm] = []
                data_query_time = 0.0
                if total_count and total_count > 0:
                    data_start = time.time()
                    sort_column = getattr(OpportunityOrm, pageable.sort or 'created_at')

                    query = (
                        select(OpportunityOrm)
                        .order_by(pageable.sql_sort(sort_column))
                        .limit(pageable.size)
                        .offset(pageable.offset)
                    )

                    if conditions:
                        query = query.where(and_(*conditions))

                    result = await session.execute(query)
                    opportunities = list(result.scalars().all())
                    data_query_time = time.time() - data_start

                total_db_time = time.time() - count_start
                logger.info(
                    f"🔍 Database Query Breakdown | Count query: {count_time:.3f}s | "
                    f"Data query: {data_query_time:.3f}s | Total DB: {total_db_time:.3f}s | "
                    f"Results: {len(opportunities)}/{total_count} | "
                    f"Filters: deadline={deadline_keyword}, expired={expired}, type={type_category}"
                )
                return opportunities, total_count or 0

            except Exception as e:
                logger.error(
                    f"Error retrieving paged opportunities with filters: {e}",
                    exc_info=True,
                )
                raise

    async def get_opportunities_by_skills_and_deadline(
        self,
        skills: List[str],
        pageable,
        deadline_keyword: Optional[Literal['day', 'week', 'month', 'year']],
        expired: bool = False,
        type_category: Optional[str] = None,
    ) -> Tuple[List[OpportunityOrm], int]:
        """
        Get opportunities that match user skills and fall within an optional
        upcoming deadline window.

        Args:
            skills: List of user's key skills
            pageable: Pagination parameters
            deadline_keyword: Optional deadline window: 'day', 'week', 'month', 'year'
            expired: If True, return only expired opportunities
            type_category: Optional category filter: 'bounties', 'projects', 'grants', 'events'
        """
        logger.debug(
            f"Searching for opportunities matching skills {skills} "
            f"with deadline filter '{deadline_keyword}', type_category: {type_category}, "
            f"expired: {expired}"
        )

        if not skills:
            logger.warning("No user skills provided")
            return [], 0

        async with get_db_session() as session:
            try:
                skill_conditions = [OpportunityOrm.key_skills.contains(
                    skill) for skill in skills]
                skill_condition = or_(*skill_conditions)

                conditions = [skill_condition]

                # Base live/expired filter
                now = datetime.datetime.now(datetime.timezone.utc)
                if expired:
                    conditions.append(OpportunityOrm.deadline < now)
                    if deadline_keyword:
                        logger.warning(
                            "get_opportunities_by_skills_and_deadline: 'expired=True' used together "
                            "with deadline filter; ignoring deadline filter as it only applies to "
                            "upcoming windows."
                        )
                else:
                    conditions.append(OpportunityOrm.deadline >= now)

                    # Optional upcoming window for live opportunities
                    deadline_range = get_deadline_range(deadline_keyword)
                    if deadline_range:
                        _, end = deadline_range
                        conditions.append(OpportunityOrm.deadline <= end)

                # Optional type category filter
                opportunity_types = get_opportunity_types_for_category(
                    type_category)
                if opportunity_types:
                    conditions.append(
                        OpportunityOrm.opportunity_type.in_(opportunity_types))

                combined_condition = and_(*conditions)

                # Count
                count_query = select(func.count()).select_from(OpportunityOrm).where(
                    combined_condition
                )
                total_count = (await session.execute(count_query)).scalar() or 0

                opportunities: List[OpportunityOrm] = []
                if total_count and total_count > 0:
                    sort_column = getattr(OpportunityOrm, pageable.sort or 'created_at')
                    query = (
                        select(OpportunityOrm)
                        .where(combined_condition)
                        .order_by(pageable.sql_sort(sort_column))
                        .limit(pageable.size)
                        .offset(pageable.offset)
                    )

                    result = await session.execute(query)
                    opportunities = list(result.scalars().all())

                logger.debug(
                    f"Found {len(opportunities)} opportunities matching skills and deadline "
                    f"filter '{deadline_keyword}' out of {total_count} total"
                )
                return opportunities, total_count or 0

            except Exception as e:
                logger.error(
                    f"Error retrieving opportunities by skills {skills} "
                    f"and deadline filter '{deadline_keyword}': {e}",
                    exc_info=True,
                )
                raise
