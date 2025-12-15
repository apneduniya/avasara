from typing import List, Optional, Tuple

from sqlalchemy import select, func, or_

from app.models.repository.opportunity import OpportunityOrm
from app.repository.core.repository import GenericRepository
from app.repository.core.session import get_db_session
from app.core.logging import logger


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
        logger.debug(f"Searching for opportunity by platform name: {platform_name}")
        
        if not platform_name or not platform_name.strip():
            logger.warning("Empty platform name provided to get_by_platform_name")
            return []
            
        async with get_db_session() as session:
            try:
                stmt = select(OpportunityOrm).where(OpportunityOrm.platform_name == platform_name)
                result = await session.execute(stmt)
                opportunities = result.scalars().all()
                
                if opportunities:
                    logger.debug(f"Found opportunity for platform: {platform_name}")
                    return opportunities
                else:
                    logger.debug(f"No opportunity found for platform: {platform_name}")
                    return []
            except Exception as e:
                logger.error(f"Error retrieving opportunity by platform name {platform_name}: {e}", exc_info=True)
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
        logger.debug(f"Searching for opportunity by platform name: {platform_name} and platform_id: {platform_id}")
        
        if not platform_name or not platform_name.strip():
            logger.warning("Empty platform name provided to get_by_platform_name_and_platform_id")
            return None
            
        if not platform_id or not platform_id.strip():
            logger.warning("Empty platform_id provided to get_by_platform_name_and_platform_id")
            return None
            
        async with get_db_session() as session:
            try:
                stmt = select(OpportunityOrm).where(
                    OpportunityOrm.platform_name == platform_name, 
                    OpportunityOrm.platform_id == platform_id
                )
                result = await session.execute(stmt)
                opportunities = result.scalars().all()
                
                if opportunities:
                    # If multiple opportunities found, log warning and return the first one
                    if len(opportunities) > 1:
                        duplicate_ids = [str(opp.id) for opp in opportunities]
                        logger.warning(f"Multiple opportunities found for platform: {platform_name}, platform_id: {platform_id}. Database IDs: {duplicate_ids}. Returning the first one.")
                        
                    opportunity = opportunities[0]
                    logger.debug(f"Found opportunity for platform: {platform_name}, platform_id: {platform_id}")
                    return opportunity
                else:
                    logger.debug(f"No opportunity found for platform: {platform_name}, platform_id: {platform_id}")
                    return None
            except Exception as e:
                logger.error(f"Error retrieving opportunity by platform {platform_name} and platform_id {platform_id}: {e}", exc_info=True)
                raise

    async def get_opportunities_by_skills(self, skills: List[str], pageable) -> Tuple[List[OpportunityOrm], int]:
        """
        Get opportunities that match user skills with pagination.
        
        Args:
            skills (List[str]): List of user's key skills
            pageable: Pagination parameters
            
        Returns:
            Tuple[List[OpportunityOrm], int]: Tuple of opportunities and total count
        """
        logger.debug(f"Searching for opportunities matching skills: {skills}")
        
        if not skills:
            logger.warning("No user skills provided")
            return [], 0
            
        async with get_db_session() as session:
            try:
                # Match opportunities where any of the skills in the list are present in key_skills
                skill_conditions = [OpportunityOrm.key_skills.contains(skill) for skill in skills]
                
                # Get total count of matching opportunities
                count_query = select(func.count()).select_from(OpportunityOrm).where(
                    or_(*skill_conditions)
                )
                total_count = (await session.execute(count_query)).scalar()
                
                opportunities = []
                if total_count > 0:
                    # Get paginated results
                    sort_column = getattr(OpportunityOrm, pageable.sort)
                    query = (
                        select(OpportunityOrm)
                        .where(or_(*skill_conditions))
                        .order_by(pageable.sql_sort(sort_column))
                        .limit(pageable.size)
                        .offset(pageable.offset)
                    )
                    
                    result = await session.execute(query)
                    opportunities = result.scalars().all()
                
                logger.debug(f"Found {len(opportunities)} opportunities matching user skills out of {total_count} total")
                return opportunities, total_count
                
            except Exception as e:
                logger.error(f"Error retrieving opportunities by skills {skills}: {e}", exc_info=True)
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
                logger.error(f"Error getting active opportunities count: {e}", exc_info=True)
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
                
                logger.debug(f"Found {len(rewards)} opportunities with reward amounts")
                return rewards
            except Exception as e:
                logger.error(f"Error getting opportunities with rewards: {e}", exc_info=True)
                raise
