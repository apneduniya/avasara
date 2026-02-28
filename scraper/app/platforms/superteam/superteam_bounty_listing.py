import typing as t
import time
import uuid

from app.core.logging import logger
from app.utils.html_sanitizer import HTMLSanitizerAdvanced
from app.core.resource_hub import ResourceHub
from app.core.api import APIService
from app.platforms.superteam.routes import SuperteamAPIRoutes
from shared.constants.timestamp import utc_now
from app.repository.opportunity import OpportunityRepository
from shared.schemas.opportunity import OpportunitySchema
from shared.utils.slug import generate_slug
from app.utils.text_normalizer import normalize_description_text
from app.platforms.superteam.models import SuperteamListing, SuperteamListingDetails
from app.service.monitoring import ScraperMonitor
import asyncio


class SuperteamBountyListingResourceHub(ResourceHub):
    """
    Resource hub for superteam bounty listings.
    Fetches and processes bounty listings from Superteam's API.
    """
    
    def __init__(self):
        self.api = APIService(
            service_name="superteam_bounty_listing",
            base_url=SuperteamAPIRoutes.BASE,
            max_requests_per_minute=60,
            retry_attempts=3,
            retry_backoff_factor=2.0,
        )
        self.raw_resource_data = []
        self.opportunity_repository = OpportunityRepository()
        self.platform_name = "superteam"

        logger.info(
            f"🎯 Superteam Platform Initialized | "
            f"Platform: superteam | Interval: {60 * 60 * 12}s (12 hours) | "
            f"API: {SuperteamAPIRoutes.BASE}"
        )

    @property
    def interval_time(self) -> int:
        return 60 * 60 * 12  # 12 hours

    def fetch(self) -> t.List[t.Dict]:
        start_time = time.time()
        params = {
            "tab": "bounties",
            "status": "open",
            "sortBy": "Date",
            "order": "asc",
        }
        try:
            logger.info(
                f"📥 Fetching Bounties | Platform: Superteam | "
                f"Endpoint: {SuperteamAPIRoutes.SUPERTEAM_BOUNTY_LISTINGS.value} | Params: {params}"
            )
            data = self.api.get(SuperteamAPIRoutes.SUPERTEAM_BOUNTY_LISTINGS, params=params)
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
        """Remove bounties that already exist in the database."""
        if not self.raw_resource_data:
            logger.warning(
                f"⚠️  No Raw Data | Platform: superteam | "
                f"Status: Nothing to filter"
            )
            return []
        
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
        
        existing_opportunities = await self.opportunity_repository.get_by_platform_name_and_multiple_platform_ids(
            self.platform_name,
            platform_ids
        )
        
        existing_platform_ids = {opp.platform_id for opp in existing_opportunities}
        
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

    async def post_process_opportunities(self, opportunities: t.List[OpportunitySchema]) -> t.List[OpportunitySchema]:
        """
        Post-process opportunities after generation.
        Ensures each opportunity has a unique, SEO-friendly slug.
        Strictly uses generate_slug for slug formatting, but manages all fallback logic here.
        """
        used_slugs: set[str] = set()
        for opportunity in opportunities:
            slug = await self._generate_slug(opportunity, used_slugs)
            opportunity.slug = slug
            used_slugs.add(slug)
            
        # Populate latitude and longitude for non-remote locations
        opportunities = await self._populate_lat_long(opportunities)
        
        return opportunities

    def _pre_process_cleanup(self, mapped_data: dict) -> dict:
        """Remove unnecessary data to reduce LLM token usage."""
        keys_to_remove = [
            "commitmentDate",
            "eligibility",
            "usdValue",
            "tokenUsdAtPublish",
            "sponsorId",
            "pocId",
            "source",
            "isPublished",
            "isFeatured",
            "isActive",
            "isArchived",
            "createdAt",
            "updatedAt",
            "templateId",
            "hackathonprize",
            "references",
            "publishedAt",
            "isPrivate",
            "hackathonId",
            "shouldSendEmail",
            "isFndnPaying",
            "discordMessageIds",
            "telegramMessageIds",
            "ai",
            "publishedBy",
            "XWeeklyThread",
            "XStandalonePost",
            "poc",
            "Hackathon",
            "_count",
            "count",
            "id",
            "status",
            "agentAccess"
        ]
        for key in keys_to_remove:
            mapped_data.pop(key, None)
        return mapped_data

    @property
    def resource_data(self) -> t.List[t.Dict]:
        """Get processed bounty listing data with additional metadata."""
        if not self.raw_resource_data:
            logger.warning(
                f"⚠️  No Raw Data | Platform: superteam | "
                f"Status: Nothing to process"
            )
            return []

        try:
            details_list: t.List[t.Dict] = []
            data_to_process = self.raw_resource_data
            
            max_bounties = 10
            if len(data_to_process) > max_bounties:
                logger.info(
                    f"⚠️  Rate Limit Protection | Platform: superteam | "
                    f"Available: {len(data_to_process)} bounties | Limiting to: {max_bounties}"
                )
                data_to_process = data_to_process[:max_bounties]
            
            logger.info(
                f"🔄 Fetching Bounty Details | Platform: superteam | "
                f"Bounties to fetch: {len(data_to_process)}"
            )
            for i, item in enumerate(data_to_process):
                try:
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

            data = [item.copy() for item in details_list]
            logger.debug(
                f"🔄 Transforming Data | Platform: superteam | "
                f"Details fetched: {len(details_list)}"
            )
            
            for i, item in enumerate(data):
                # Validate with Pydantic model
                try:
                    SuperteamListingDetails(**item)
                except Exception as model_exc:
                    logger.warning(f"Failed to parse Superteam Listing Details as Pydantic model: {model_exc}")
                    asyncio.create_task(ScraperMonitor.notify_schema_change_warning(
                        platform=self.platform_name,
                        endpoint="SUPERTEAM_BOUNTY_LISTINGS_DETAILS",
                        error=str(model_exc)
                    ))
                
                item["know_more_link"] = f"https://superteam.fun/earn/listing/{item['slug']}"
                item["platform_name"] = self.platform_name
                item["fetched_at"] = utc_now()
                item["company_logo"] = item.get("sponsor", {}).get("logo") 
                item["company_name"] = item.get("sponsor", {}).get("name")
                item["opportunity_type"] = item.get("type", "bounty")
                item["location"] = item.get("location") if item.get("location") != "Global" else "remote"
                
                item.pop("slug", None)
                
                if "description" in item:
                    item["description"] = HTMLSanitizerAdvanced().sanitize_with_structure(item["description"])
                    item["description"] = normalize_description_text(item["description"])

                # Remove unnecessary keys from dictionary to save LLM tokens
                data[i] = self._pre_process_cleanup(item)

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

    async def _generate_slug(self, opportunity: OpportunitySchema, used_slugs: set[str] | None = None) -> str:
        """
        Generate a unique slug for an opportunity.

        Args:
            opportunity: The opportunity to generate a slug for
            used_slugs: Set of slugs already used in this batch

        Returns:
            A unique slug for the opportunity
        """
        if used_slugs is None:
            used_slugs = set()
        max_length = 60

        # Try title as base input for generate_slug
        base = opportunity.title or ""
        slug_candidate = generate_slug(base, max_length=max_length)

        # Ensure uniqueness: check DB and local batch (fallback to uuid-based slug if still not unique)
        try_count = 0
        base_slug = slug_candidate
        used_candidates = {slug_candidate}  # Track all candidates tried in this session
        while (
            slug_candidate in used_slugs or
            not slug_candidate or
            not await self.opportunity_repository.is_slug_available(slug_candidate)
        ):
            # Generate a new candidate by adding numeric suffix to base
            counter = try_count + 1
            candidate = f"{base_slug}-{counter}"
            if len(candidate) > max_length:
                # Truncate base to fit suffix
                base_slug = base_slug[:max_length - len(f"-{counter}")]
                candidate = f"{base_slug}-{counter}"

            # Make sure we haven't tried this exact candidate before in this session
            while candidate in used_candidates and counter < 1000:
                counter += 1
                candidate = f"{base_slug}-{counter}"
                if len(candidate) > max_length:
                    base_slug = base_slug[:max_length - len(f"-{counter}")]
                    candidate = f"{base_slug}-{counter}"

            slug_candidate = candidate
            used_candidates.add(slug_candidate)
            try_count += 1

            # Extreme edge-case escape hatch
            if try_count > 1000:
                logger.warning(
                    f"⚠️  Slug Generation Failed (edge case) | Platform: superteam | Opportunity ID: {opportunity.id} | Title: {opportunity.title} | "
                    f"Slug: {slug_candidate} | Try count: {try_count}"
                )
                slug_candidate = f"opportunity-{str(uuid.uuid4())[:8]}"
                break

        opportunity.slug = slug_candidate
        used_slugs.add(slug_candidate)

        return slug_candidate
