import typing as t
import asyncio
from abc import ABC, abstractmethod

from app.core.logging import logger
from infra.config import config
from app.service.monitoring import ScraperMonitor
from shared.schemas.opportunity import OpportunitySchema
from app.agent.opportunity import OpportunityProcessor
from infra.geoapify import geoapify_client


class BaseResourceHub(ABC):
    """Abstract base class for resource hubs"""
    
    @abstractmethod
    def fetch(self) -> t.List[t.Dict]:
        """Fetch opportunities from the platform"""
        pass

    @abstractmethod
    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        """Check and remove existing opportunities from the list."""
        pass

    @abstractmethod
    async def post_process_opportunities(self, opportunities: t.List[OpportunitySchema]) -> t.List[OpportunitySchema]:
        """Post-process opportunities after generation"""
        pass

    @property
    @abstractmethod
    def resource_data(self) -> t.List:
        """Get processed resource data with additional metadata."""
        pass

    @property
    @abstractmethod
    def interval_time(self) -> int:
        """Get the interval time for fetching resources (in seconds)"""
        pass


class ResourceHub(BaseResourceHub):
    """Concrete implementation of resource hub with common functionality"""
    
    @t.final
    async def generate_opportunity(
        self, 
        chunk_size: t.Optional[int] = None, 
        max_concurrent_requests: t.Optional[int] = None
    ) -> t.Optional[t.Tuple[t.List[OpportunitySchema], t.Dict[str, t.Any]]]:
        """
        Convert fetched data into OpportunitySchema objects with rate limit protection.
        Returns a tuple of (opportunities, metrics_dict).
        """
        if not self.resource_data:
            logger.warning("No resource data available to generate opportunities")
            return None
        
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
                    f"Output: 0"
                )
                return None

            processed_opportunities = await self.post_process_opportunities(opportunity_data)

            conversion_rate = (len(processed_opportunities) / len(self.resource_data)) * 100
            
            metrics = {
                "total_tokens": opportunity_processor.total_tokens_consumed,
                "input_tokens": opportunity_processor.total_input_tokens,
                "output_tokens": opportunity_processor.total_output_tokens,
                "model": opportunity_processor.model.value if hasattr(opportunity_processor.model, 'value') else str(opportunity_processor.model)
            }

            logger.info(
                f"✅ Opportunity Generation Complete | "
                f"Generated: {len(processed_opportunities)} opportunities | "
                f"From: {len(self.resource_data)} resources | "
                f"Conversion rate: {conversion_rate:.1f}% | "
                f"Tokens: {metrics['total_tokens']} (In: {metrics['input_tokens']}, Out: {metrics['output_tokens']}) | "
                f"Model: {metrics['model']}"
            )
            return processed_opportunities, metrics
        except Exception as e:
            # Send Discord notification for LLM/API Failure
            try:
                # We can try to guess the provider or just use "LLM Processor"
                await ScraperMonitor.notify_api_failure("LLM Processor", str(e))
            except Exception as discord_err:
                logger.warning(f"Failed to send Discord notification for LLM failure: {discord_err}")

            error_type = type(e).__name__
            logger.error(
                f"❌ Opportunity Generation Failed | Error type: {error_type} | "
                f"Resources attempted: {len(self.resource_data)} | "
                f"Details: {str(e)[:300]}"
            )
            raise

    async def _populate_lat_long(self, opportunities: t.List[OpportunitySchema]) -> t.List[OpportunitySchema]:
        """Fetch and populate latitude and longitude using Geoapify client for non-remote locations."""
        
        # Limit to 5 concurrent requests to respect Geoapify free tier limits
        semaphore = asyncio.Semaphore(5)
        
        async def fetch_coords(opp: OpportunitySchema):
            if not opp.location or opp.location.lower().strip() == "remote":
                return opp
                
            async with semaphore:
                try:
                    coords = await geoapify_client.geocode(opp.location)
                    if coords:
                        opp.latitude = str(coords[0])
                        opp.longitude = str(coords[1])
                    await asyncio.sleep(0.2)  # Small delay to keep within rate limits
                except Exception as e:
                    logger.warning(f"Failed to fetch coordinates for location '{opp.location}': {str(e)[:200]}")
            return opp

        tasks = [fetch_coords(opp) for opp in opportunities]
        await asyncio.gather(*tasks)
            
        return opportunities
