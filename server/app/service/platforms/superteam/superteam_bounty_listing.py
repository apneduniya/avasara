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
from app.utils.scraping_ant import ScrapingAntAPIService


class SuperteamBountyListingResourceHub(ResourceHub):
    """
    Resource hub for superteam bounty listings.
    Fetches and processes bounty listings from Superteam's API.
    """
    
    def __init__(self):
        self.api = ScrapingAntAPIService(
            service_name="superteam_bounty_listing",
            base_url=SuperteamAPIRoutes.BASE,
            max_requests_per_minute=60,  # Reasonable rate limit (we control timing manually)
            retry_attempts=3,  # Standard retries with backoff
            retry_backoff_factor=2.0,  # Standard backoff between retries
        )
        self.raw_resource_data = []
        self.opportunity_repository = OpportunityRepository()
        self.platform_name = "superteam"

        logger.info(
            f"🎯 Superteam Platform Initialized | "
            f"Platform: superteam | Interval: {60 * 60 * 2}s (2 hours) | "
            f"API: {SuperteamAPIRoutes.BASE}"
        )

    @property
    def interval_time(self) -> int:
        return 60 * 60 * 12  # 12 hours - less frequent fetching to avoid rate limits

    def fetch(self) -> t.List[t.Dict]:
        start_time = time.time()
        try:
            logger.info(
                f"📥 Fetching Bounties | Platform: Superteam | "
                f"Endpoint: {SuperteamAPIRoutes.SUPERTEAM_BOUNTY_LISTINGS.value}"
            )
            data = self.api.get(SuperteamAPIRoutes.SUPERTEAM_BOUNTY_LISTINGS)
            if not isinstance(data, list):
                logger.error(
                    f"❌ Invalid Response Format | Platform: Superteam | "
                    f"Expected: list | Got: {type(data).__name__}"
                )
                return []

            elapsed = time.time() - start_time
            logger.info(
                f"✅ Fetch Complete | Platform: Superteam | "
                f"Total bounties fetched: {len(data)} | Duration: {elapsed:.2f}s"
            )
            self.raw_resource_data = data
            return data
        except Exception as e:
            elapsed = time.time() - start_time
            error_type = type(e).__name__
            logger.error(
                f"❌ Fetch Failed | Platform: Superteam | Error type: {error_type} | "
                f"Duration: {elapsed:.2f}s | Details: {str(e)[:300]}"
            )
            raise

    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        """
        Remove bounties that already exist in the database using batch query optimization.
        
        Returns:
            Filtered list of new bounties
        """
        if not self.raw_resource_data:
            logger.warning(
                f"⚠️  No Raw Data | Platform: superteam | "
                f"Status: Nothing to filter"
            )
            return []
        
        # Extract all platform IDs from raw data
        platform_ids = []
        item_id_to_item = {}
        skipped_no_id = 0
        
        for item in self.raw_resource_data:
            platform_id = item.get("id")
            if platform_id:
                platform_ids.append(platform_id)
                item_id_to_item[platform_id] = item
            else:
                skipped_no_id += 1
                logger.debug(f"⏭️  Skipped (no ID) | Title: {item.get('title', 'Unknown')}")
        
        if not platform_ids:
            logger.warning(
                f"⚠️  No Valid IDs | Platform: superteam | "
                f"Raw data count: {len(self.raw_resource_data)} | Valid IDs: 0"
            )
            return []
        
        logger.debug(
            f"🔍 Duplicate Check Starting | Platform: superteam | "
            f"Checking {len(platform_ids)} platform IDs against database | Skipped: {skipped_no_id}"
        )
        
        # Batch query: fetch all existing opportunities in one database call
        existing_opportunities = await self.opportunity_repository.get_by_platform_name_and_multiple_platform_ids(
            self.platform_name,
            platform_ids
        )
        
        # Create set of existing platform IDs for O(1) lookup
        existing_platform_ids = {opp.platform_id for opp in existing_opportunities}
        
        # Filter out existing opportunities
        filtered_data = []
        for platform_id, item in item_id_to_item.items():
            if platform_id in existing_platform_ids:
                logger.debug(f"Removing existing opportunity: {item.get('title', platform_id)}")
            else:
                logger.debug(f"No existing opportunity found: {item.get('title', platform_id)}")
                filtered_data.append(item)
        
        removed_count = len(existing_platform_ids)
        self.raw_resource_data = filtered_data
        
        duplicate_rate = (removed_count / len(platform_ids)) * 100 if platform_ids else 0
        logger.info(
            f"✅ Duplicate Check Complete | Platform: superteam | "
            f"Total checked: {len(platform_ids)} | Existing: {removed_count} ({duplicate_rate:.1f}%) | "
            f"New bounties: {len(filtered_data)} | Status: Ready for processing"
        )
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
            logger.warning(
                f"⚠️  No Raw Data | Platform: superteam | "
                f"Status: Nothing to process"
            )
            return []

        try:
            details_list: t.List[t.Dict] = []
            data_to_process = self.raw_resource_data
            
            # Limit to reasonable number to avoid rate limits
            max_bounties = 10  # Process max 10 bounties to avoid rate limits
            if len(data_to_process) > max_bounties:
                logger.info(
                    f"⚠️  Rate Limit Protection | Platform: superteam | "
                    f"Available: {len(data_to_process)} bounties | Limiting to: {max_bounties} | "
                    f"Reason: Prevent API rate limits"
                )
                data_to_process = data_to_process[:max_bounties]
            
            logger.info(
                f"🔄 Fetching Bounty Details | Platform: superteam | "
                f"Bounties to fetch: {len(data_to_process)}"
            )
            for i, item in enumerate(data_to_process):
                try:
                    # Add RANDOM delay between requests to avoid predictable patterns (as per Scrape.do docs)
                    # if i > 0:
                    #     sleep_time = random.uniform(8, 14)  # Random delay between 8-14 seconds
                    #     logger.debug(f"Sleeping for {sleep_time:.1f} seconds to avoid rate limiting...")
                    #     time.sleep(sleep_time)
                    
                    slug = item.get('slug', 'unknown')
                    logger.debug(
                        f"📄 Fetching Bounty Detail | Platform: superteam | "
                        f"Progress: {i+1}/{len(data_to_process)} | Slug: {slug}"
                    )
                    details = self.api.get(SuperteamAPIRoutes.SUPERTEAM_BOUNTY_LISTINGS_DETAILS, slug=item['slug'])
                    if not isinstance(details, dict):
                        logger.warning(
                            f"⚠️  Invalid Detail Format | Platform: superteam | "
                            f"Slug: {slug} | Expected: dict | Got: {type(details).__name__}"
                        )
                        continue
                    details_list.append(details)
                except Exception as e:
                    slug = item.get('slug', 'unknown')
                    logger.warning(
                        f"⚠️  Detail Fetch Failed | Platform: superteam | "
                        f"Slug: {slug} | Error: {str(e)[:200]}"
                    )
                    continue

            # Process the fetched details. Deep copy the data to avoid modifying the original data.
            data = [item.copy() for item in details_list]
            logger.debug(
                f"🔄 Transforming Data | Platform: superteam | "
                f"Details fetched: {len(details_list)}"
            )
            
            for item in data:
                # Add extra metadata
                item["bounty_link"] = f"https://earn.superteam.fun/listing/{item['slug']}"
                item["platform_name"] = self.platform_name
                item["fetched_at"] = datetime.datetime.now(datetime.UTC) # Just for helping LLM to understand the data better
                item["company_logo"] = item.get("sponsor", {}).get("logo") 
                item["company_name"] = item.get("sponsor", {}).get("name")
                
                # Remove unnecessary fields
                item.pop("slug", None)
                
                # Sanitize description
                if "description" in item:
                    item["description"] = HTMLSanitizerAdvanced().sanitize_with_structure(item["description"])

            success_rate = (len(data) / len(data_to_process)) * 100 if data_to_process else 0
            logger.info(
                f"✅ Transformation Complete | Platform: superteam | "
                f"Successfully transformed: {len(data)} | "
                f"Attempted: {len(data_to_process)} | "
                f"Success rate: {success_rate:.1f}%"
            )
            return data
        except Exception as e:
            error_type = type(e).__name__
            logger.error(
                f"❌ Transformation Error | Platform: superteam | Error type: {error_type} | "
                f"Details: {str(e)[:300]}"
            )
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
