import typing as t
from abc import ABC, abstractmethod

from app.core.logging import logger
from app.config.settings import config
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
    async def generate_opportunity(
        self, 
        chunk_size: t.Optional[int] = None, 
        max_concurrent_requests: t.Optional[int] = None
    ) -> t.Optional[t.List[OpportunitySchema]]:
        """
        Convert fetched data into OpportunitySchema objects with rate limit protection.

        Args:
            chunk_size (Optional[int]): Chunk size for processing opportunities. 
                Defaults to config.LLM_CHUNK_SIZE (10 for rate limit safety).
            max_concurrent_requests (Optional[int]): Maximum concurrent LLM requests. 
                Defaults to config.LLM_MAX_CONCURRENT_REQUESTS (2).
        
        Returns:
            List[OpportunitySchema]: Processed opportunities
        """
        if not self.resource_data:
            logger.warning("No resource data available to generate opportunities")
            return None
        
        # Use config values if not explicitly provided
        chunk_size = chunk_size or config.LLM_CHUNK_SIZE
        max_concurrent_requests = max_concurrent_requests or config.LLM_MAX_CONCURRENT_REQUESTS
        
        try:
            logger.info(
                f"🚀 Starting Opportunity Generation | "
                f"Raw resources: {len(self.resource_data)} | "
                f"Processing config: chunk_size={chunk_size}, max_concurrent={max_concurrent_requests}"
            )

            opportunity_processor = OpportunityProcessor(
                chunk_size=chunk_size,
                max_concurrent_requests=max_concurrent_requests
            )
            opportunity_data = await opportunity_processor.process_opportunities_by_chunk(self.resource_data)

            if opportunity_data is None:
                logger.warning(
                    f"⚠️  No Opportunities Generated | Input resources: {len(self.resource_data)} | "
                    f"Output: 0 | Possible cause: All processing chunks failed or returned empty"
                )
                return None
            
            conversion_rate = (len(opportunity_data) / len(self.resource_data)) * 100
            logger.info(
                f"✅ Opportunity Generation Complete | "
                f"Generated: {len(opportunity_data)} opportunities | "
                f"From: {len(self.resource_data)} resources | "
                f"Conversion rate: {conversion_rate:.1f}%"
            )
            return opportunity_data
        except Exception as e:
            error_type = type(e).__name__
            logger.error(
                f"❌ Opportunity Generation Failed | Error type: {error_type} | "
                f"Resources attempted: {len(self.resource_data)} | "
                f"Details: {str(e)[:300]}"
            )
            raise 