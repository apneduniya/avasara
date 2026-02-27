import typing as t
import time
import uuid
import asyncio

from app.core.logging import logger
from app.core.resource_hub import ResourceHub
from app.core.api import APIService
from app.utils.scraping_ant import ScrapingAntAPIService
from app.platforms.peerlist.routes import PeerlistAPIRoutes
from app.platforms.peerlist.helper.mapper import PeerlistMapper
from app.repository.opportunity import OpportunityRepository
from shared.schemas.opportunity import OpportunitySchema
from shared.utils.slug import generate_slug
from app.service.monitoring import ScraperMonitor


class PeerlistJobsResourceHub(ResourceHub):
    """
    Resource hub for Peerlist jobs.
    Fetches and processes job listings from Peerlist's API.
    """
    
    def __init__(self):
        self.api = ScrapingAntAPIService(
            service_name="peerlist_jobs",
            base_url=PeerlistAPIRoutes.BASE,
            max_requests_per_minute=60,
            retry_attempts=3,
            retry_backoff_factor=2.0,
        )
        self.raw_resource_data = []
        self.opportunity_repository = OpportunityRepository()
        self.platform_name = "peerlist"

        logger.info(
            f"🎯 Peerlist Platform Initialized | "
            f"Platform: peerlist | Interval: {60 * 60 * 12}s (12 hours) | "
            f"API: {PeerlistAPIRoutes.BASE.value}"
        )

    @property
    def interval_time(self) -> int:
        return 60 * 60 * 12  # 12 hours

    def _eliminate_invalid_jobs(self, jobs: t.List[t.Dict]) -> t.List[t.Dict]:
        """Remove jobs that don't have an applyLink or applyWPeerlist field with construction data."""
        valid_jobs = []
        for job in jobs:
            apply_link = job.get("applyLink")
            apply_w_peerlist = job.get("applyWPeerlist")
            
            # If it has a direct apply link, it's valid
            if apply_link:
                valid_jobs.append(job)
                continue
            
            # If it doesn't have applyLink but has applyWPeerlist, 
            # it MUST have profileHandle and jobId to construct the URL
            if apply_w_peerlist:
                company = job.get("company", {})
                profile_handle = company.get("profileHandle")
                job_id = job.get("jobId")
                
                if profile_handle and job_id:
                    valid_jobs.append(job)
                else:
                    logger.debug(f"Eliminating job (applyWPeerlist enabled but missing handle or ID): {job.get('jobTitle', 'Unknown')}")
                continue
            
            # Neither method available
            logger.debug(f"Eliminating job (missing application link): {job.get('jobTitle', 'Unknown')}")
        
        eliminated_count = len(jobs) - len(valid_jobs)
        if eliminated_count > 0:
            logger.info(f"🚫 Eliminated {eliminated_count} invalid jobs (no valid application method)")
            
        return valid_jobs

    def fetch(self) -> t.List[t.Dict]:
        start_time = time.time()
        try:
            logger.info(
                f"📥 Fetching Jobs | Platform: Peerlist | "
                f"Endpoint: {PeerlistAPIRoutes.PEERLIST_JOBS.value}"
            )
            response = self.api.get(PeerlistAPIRoutes.PEERLIST_JOBS)
            
            if not isinstance(response, dict) or not response.get("success"):
                logger.error(
                    f"❌ API Error | Platform: Peerlist | "
                    f"Response: {response}"
                )
                return []

            jobs = response.get("data", {}).get("jobs", [])
            if not isinstance(jobs, list):
                logger.error(
                    f"❌ Invalid Response Format | Platform: Peerlist | "
                    f"Expected: list | Got: {type(jobs).__name__}"
                )
                return []

            # Filter out invalid jobs
            jobs = self._eliminate_invalid_jobs(jobs)

            elapsed = time.time() - start_time
            logger.info(
                f"✅ Fetch Complete | Platform: Peerlist | "
                f"Total jobs fetched: {len(jobs)} | Duration: {elapsed:.2f}s"
            )
            self.raw_resource_data = jobs
            return jobs
        except Exception as e:
            elapsed = time.time() - start_time
            error_type = type(e).__name__
            logger.error(
                f"❌ Fetch Failed | Platform: Peerlist | Error type: {error_type} | "
                f"Duration: {elapsed:.2f}s | Details: {str(e)[:300]}"
            )
            raise

    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        """Remove jobs that already exist in the database."""
        if not self.raw_resource_data:
            logger.warning(
                f"⚠️  No Raw Data | Platform: peerlist | "
                f"Status: Nothing to filter"
            )
            return []
        
        platform_ids = []
        item_id_to_item = {}
        skipped_no_id = 0
        
        for item in self.raw_resource_data:
            platform_id = item.get("jobId")
            if platform_id:
                platform_ids.append(platform_id)
                item_id_to_item[platform_id] = item
            else:
                skipped_no_id += 1
        
        if not platform_ids:
            logger.warning(
                f"⚠️  No Valid IDs | Platform: peerlist | "
                f"Raw data count: {len(self.raw_resource_data)} | Valid IDs: 0"
            )
            return []
        
        logger.debug(
            f"🔍 Duplicate Check Starting | Platform: peerlist | "
            f"Checking {len(platform_ids)} platform IDs | Skipped: {skipped_no_id}"
        )
        
        existing_opportunities = await self.opportunity_repository.get_by_platform_name_and_multiple_platform_ids(
            self.platform_name,
            platform_ids
        )
        
        existing_platform_ids = {opp.platform_id for opp in existing_opportunities}
        
        filtered_data = []
        for platform_id, item in item_id_to_item.items():
            if platform_id in existing_platform_ids:
                logger.debug(f"Removing existing job: {item.get('jobTitle', platform_id)}")
            else:
                filtered_data.append(item)
        
        removed_count = len(existing_platform_ids)
        self.raw_resource_data = filtered_data
        
        logger.info(
            f"✅ Duplicate Check Complete | Platform: peerlist | "
            f"Total checked: {len(platform_ids)} | Existing: {removed_count} | "
            f"New jobs: {len(filtered_data)}"
        )
        return self.raw_resource_data

    async def post_process_opportunities(self, opportunities: t.List[OpportunitySchema]) -> t.List[OpportunitySchema]:
        """Post-process opportunities after generation."""
        used_slugs: set[str] = set()
        for opportunity in opportunities:
            slug = await self._generate_slug(opportunity, used_slugs)
            opportunity.slug = slug
            used_slugs.add(slug)
            
        # Populate latitude and longitude for non-remote locations
        opportunities = await self._populate_lat_long(opportunities)
        
        return opportunities

    @property
    def resource_data(self) -> t.List[t.Dict]:
        """Get processed job data with additional metadata."""
        if not self.raw_resource_data:
            return []

        try:
            processed_data: t.List[t.Dict] = []
            
            for item in self.raw_resource_data:
                try:
                    # Validate and map
                    mapped_item = PeerlistMapper.map_job_to_resource_dict(item, self.platform_name)
                    processed_data.append(mapped_item)
                except Exception as map_exc:
                    logger.warning(f"Failed to map Peerlist Job: {map_exc}")
                    asyncio.create_task(ScraperMonitor.notify_schema_change_warning(
                        platform=self.platform_name,
                        endpoint="PEERLIST_JOBS",
                        error=str(map_exc)
                    ))
                    continue

            return processed_data
        except Exception as e:
            logger.error(f"❌ Transformation Error | Platform: peerlist | Details: {str(e)}")
            return []

    async def _generate_slug(self, opportunity: OpportunitySchema, used_slugs: set[str] | None = None) -> str:
        """Generate a unique slug for an opportunity."""
        if used_slugs is None:
            used_slugs = set()
        max_length = 60

        base = opportunity.title or ""
        slug_candidate = generate_slug(base, max_length=max_length)

        try_count = 0
        base_slug = slug_candidate
        used_candidates = {slug_candidate}
        while (
            slug_candidate in used_slugs or
            not slug_candidate or
            not await self.opportunity_repository.is_slug_available(slug_candidate)
        ):
            counter = try_count + 1
            candidate = f"{base_slug}-{counter}"
            if len(candidate) > max_length:
                base_slug = base_slug[:max_length - len(f"-{counter}")]
                candidate = f"{base_slug}-{counter}"

            slug_candidate = candidate
            used_candidates.add(slug_candidate)
            try_count += 1

            if try_count > 1000:
                slug_candidate = f"opportunity-{str(uuid.uuid4())[:8]}"
                break

        return slug_candidate
