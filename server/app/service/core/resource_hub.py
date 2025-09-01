import typing as t
from abc import ABC, abstractmethod

from app.core.logging import logger
from app.schemas.opportunity import OpportunitySchema
from app.service.agent.opportunity import OpportunityProcessor


class BaseResourceHub(ABC):
    """
    Abstract base class for resource hubs
    """
    
    @abstractmethod
    def fetch(self) -> t.List[t.Dict]:
        """
        Fetch opportunities from the platform
        
        Returns:
            List[Dict]: Raw opportunity data

        Raises:
            ApiError: If the API request fails
        """
        pass

    @abstractmethod
    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        """
        Check and remove existing opportunities (which has already been fetched and saved in the database before) from the list.
        """
        pass

    @property
    @abstractmethod
    def resource_data(self) -> t.List:
        """
        Get processed resource data with additional metadata, if necessary.
        
        Returns:
            List: Processed resource data
        """
        pass

    @property
    @abstractmethod
    def interval_time(self) -> int:
        """
        Get the interval time for fetching resources (in seconds)
        
        Returns:
            int: Interval time in seconds
        """
        pass


class ResourceHub(BaseResourceHub):
    """
    Concrete implementation of resource hub with common functionality
    """
    
    @t.final
    async def generate_opportunity(self, chunk_size: int = 15) -> t.Optional[t.List[OpportunitySchema]]:
        """
        Convert fetched data into OpportunitySchema objects

        Args:
            chunk_size (int): Chunk size for processing opportunities. Defaults to 15.
        
        Returns:
            List[OpportunitySchema]: Processed opportunities
        """
        if not self.resource_data:
            logger.warning("No resource data available to generate opportunities")
            return None
        
        try:
            logger.info(f"Generating opportunities from {len(self.resource_data)} resources")

            opportunity_processor = OpportunityProcessor(chunk_size=chunk_size)
            opportunity_data = await opportunity_processor.process_opportunities_by_chunk(self.resource_data)

            if opportunity_data is None:
                logger.warning("No opportunities found after processing all chunks")
                return None
            
            logger.info(f"Successfully generated {len(opportunity_data)} opportunities")
            return opportunity_data
        except Exception as e:
            logger.error(f"Error generating opportunities: {e}")
            raise 