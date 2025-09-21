import typing as t
import asyncio
import datetime
import time
import random

from app.core.logging import logger

from app.utils.html_sanitizer import HTMLSanitizerAdvanced
from app.utils.scrape_do import ScrapeDoAPIService
from app.service.core.resource_hub import ResourceHub
from app.service.platforms.superteam.routes import SuperteamAPIRoutes
from app.repository.opportunity import OpportunityRepository


class SuperteamBountyListingResourceHub(ResourceHub):
    """
    Resource hub for superteam bounty listings.
    Fetches and processes bounty listings from Superteam's API.
    """
    
    def __init__(self):
        self.api = ScrapeDoAPIService(
            service_name="superteam_bounty_listing",
            base_url=SuperteamAPIRoutes.BASE,
            max_requests_per_minute=60,  # Reasonable rate limit (we control timing manually)
            retry_attempts=3,  # Standard retries with backoff
            retry_backoff_factor=2.0,  # Standard backoff between retries
        )
        self.raw_resource_data = []
        self.opportunity_repository = OpportunityRepository()
        self.platform_name = "superteam"

        logger.info("Initialized SuperteamBountyListingResourceHub")

    @property
    def interval_time(self) -> int:
        return 60 * 60 * 2  # 2 hours - less frequent fetching to avoid rate limits

    def fetch(self) -> t.List[t.Dict]:
        try:
            logger.info("Fetching Superteam bounty listings")
            data = self.api.get(SuperteamAPIRoutes.SUPERTEAM_BOUNTY_LISTINGS)
            if not isinstance(data, list):
                logger.error(f"Unexpected response format: {type(data)}")
                return []

            logger.info(f"Found {len(data)} bounty listings")
            self.raw_resource_data = data
            return data
        except Exception as e:
            logger.error(f"Error fetching Superteam bounty listings: {e}")
            raise

    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        count = 0
        
        for item in self.raw_resource_data.copy(): # Copy to avoid modifying the original list
            opportunity = await self.opportunity_repository.get_by_platform_name_and_platform_id(self.platform_name, item["id"])
            if opportunity:
                logger.debug(f"Removing existing opportunity: {item['title']}")
                del self.raw_resource_data[item] # Remove the item from the list
                count += 1
            else:
                logger.debug(f"No existing opportunity found: {item['title']}")
        
        logger.info(f"Removed {count} existing opportunities from the list")
        return self.raw_resource_data

    @property
    def resource_data(self) -> t.List[t.Dict]:
        """
        Get processed bounty listing data with additional metadata.
        Fetches details for non-duplicate bounties only and limits to 15 bounties to avoid rate limits.
        
        Returns:
            List[Dict]: Processed bounty listing data
        """
        if not self.raw_resource_data:
            logger.warning("No raw data available for processing")
            return []

        try:
            details_list: t.List[t.Dict] = []
            data_to_process = self.raw_resource_data
            
            # Limit to reasonable number to avoid rate limits
            max_bounties = 10  # Process max 10 bounties to avoid rate limits
            if len(data_to_process) > max_bounties:
                logger.info(f"Limiting {len(data_to_process)} bounties to {max_bounties} to avoid rate limits")
                data_to_process = data_to_process[:max_bounties]
            
            logger.info(f"Fetching details for {len(data_to_process)} bounty listings...")
            for i, item in enumerate(data_to_process):
                try:
                    # Add RANDOM delay between requests to avoid predictable patterns (as per Scrape.do docs)
                    if i > 0:
                        sleep_time = random.uniform(8, 14)  # Random delay between 8-14 seconds
                        logger.debug(f"Sleeping for {sleep_time:.1f} seconds to avoid rate limiting...")
                        time.sleep(sleep_time)
                    
                    logger.debug(f"Fetching details for bounty {i+1}/{len(data_to_process)}: {item.get('slug', 'unknown')}")
                    details = self.api.get(SuperteamAPIRoutes.SUPERTEAM_BOUNTY_LISTINGS_DETAILS, slug=item['slug'])
                    if not isinstance(details, dict):
                        logger.warning(f"Unexpected response format for {item.get('slug', 'unknown')}: {type(details)}")
                        continue
                    details_list.append(details)
                except Exception as e:
                    logger.warning(f"Failed to fetch details for {item.get('slug', 'unknown')}: {e}")
                    continue

            # Process the fetched details. Deep copy the data to avoid modifying the original data.
            data = [item.copy() for item in details_list]
            logger.debug("Processing bounty listings data")
            for item in data:
                # Add extra metadata
                item["bounty_link"] = f"https://earn.superteam.fun/listing/{item['slug']}"
                item["platform_name"] = self.platform_name
                item["fetched_at"] = datetime.datetime.now(datetime.UTC) # Just for helping LLM to understand the data better
                
                # Remove unnecessary fields
                item.pop("slug", None)
                
                # Sanitize description
                if "description" in item:
                    item["description"] = HTMLSanitizerAdvanced().sanitize_with_structure(item["description"])

            logger.debug(f"Processed {len(data)} bounty listings")
            return data
        except Exception as e:
            logger.error(f"Error processing bounty listings: {e}")
            return []


if __name__ == "__main__":
    from dotenv import load_dotenv

    from app.service.opportunity.data import OpportunityService
    from app.helpers.json import pretty_json

    load_dotenv()

    async def main():
        try:
            opportunity_service = OpportunityService()
            superteam_bounty_listing = SuperteamBountyListingResourceHub()

            # Fetch and remove existing opportunities
            superteam_bounty_listing.fetch()
            await superteam_bounty_listing.remove_existing_opportunities()
            
            # Generate opportunities
            opportunities = await superteam_bounty_listing.generate_opportunity()
            if opportunities is None:
                print("\nNo opportunities found\n")
                return
            
            # Save opportunities to database
            await opportunity_service.save_multiple(opportunities)

            opportunities_dict = [opp.model_dump() for opp in opportunities] 
            print(f"\n\nFetched {len(opportunities)} opportunities:")
            print(pretty_json(opportunities_dict), "\n\n")
            
        except Exception as e:
            logger.error(f"Error in main execution: {e}")
            raise

    # Run the async main function
    asyncio.run(main())
