from typing import List

from sqlalchemy import select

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

    async def get_by_platform_name(self, platform_name: str) -> OpportunityOrm:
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
            return None
            
        async with get_db_session() as session:
            try:
                stmt = select(OpportunityOrm).where(OpportunityOrm.platform_name == platform_name)
                result = await session.execute(stmt)
                opportunity = result.scalar_one_or_none()
                
                if opportunity:
                    logger.debug(f"Found opportunity for platform: {platform_name}")
                else:
                    logger.debug(f"No opportunity found for platform: {platform_name}")
                    
                return opportunity
            except Exception as e:
                logger.error(f"Error retrieving opportunity by platform name {platform_name}: {e}", exc_info=True)
                raise
        
    async def get_by_platform_name_and_platform_id(self, platform_name: str, platform_id: str) -> OpportunityOrm:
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
                opportunity = result.scalar_one_or_none()
                
                if opportunity:
                    logger.debug(f"Found opportunity for platform: {platform_name}, platform_id: {platform_id}")
                else:
                    logger.debug(f"No opportunity found for platform: {platform_name}, platform_id: {platform_id}")
                    
                return opportunity
            except Exception as e:
                logger.error(f"Error retrieving opportunity by platform {platform_name} and platform_id {platform_id}: {e}", exc_info=True)
                raise
