import typing as t
import time
import asyncio
import uuid

from app.core.logging import logger
from app.core.resource_hub import ResourceHub
from app.core.api import APIService
from app.platforms.karma.routes import KarmaAPIRoutes
from app.platforms.karma.helper.mapper import map_karma_grant_to_opportunity
from app.repository.opportunity import OpportunityRepository
from shared.schemas.opportunity import OpportunitySchema
from shared.utils.slug import generate_slug
from app.platforms.karma.models import KarmaProgram
from app.service.monitoring import ScraperMonitor


class KarmaGrantsResourceHub(ResourceHub):
    """
    Resource hub for KarmaHQ grant programs.
    Fetches and processes grant listings from KarmaHQ's API.
    """
    
    def __init__(self):
        self.api = APIService(
            service_name="karma_grants",
            base_url=KarmaAPIRoutes.BASE,
            max_requests_per_minute=60,
            retry_attempts=3,
            retry_backoff_factor=2.0,
        )
        self.raw_resource_data = []
        self.opportunity_repository = OpportunityRepository()
        self.platform_name = "karma"

        logger.info(
            f"🎯 KarmaHQ Platform Initialized | "
            f"Platform: karma | Interval: {60 * 60 * 6}s (6 hours) | "
            f"API: {KarmaAPIRoutes.BASE.value}"
        )

    @property
    def interval_time(self) -> int:
        """Fetch interval: 6 hours"""
        return 60 * 60 * 6

    def fetch(self, limit: int = 50, page: int = 1, next: bool = True, status: t.Literal["active", "inactive"] = "active") -> t.List[t.Dict]:
        """Fetch grant programs from KarmaHQ API with pagination support."""
        start_time = time.time()
        try:
            logger.info(
                f"📥 Fetching Grants | Platform: KarmaHQ | "
                f"Filter: status={status}, limit={limit}/page"
            )
            all_programs = []
            
            params = {
                "limit": limit,
                "page": page,
                "status": status
            }
            
            data = self.api.get(KarmaAPIRoutes.REGISTRY, params=params)
            
            if not isinstance(data, dict):
                logger.error(f"Unexpected response format: {type(data)}")
                return []
            
            programs = data.get("programs", [])
            if not isinstance(programs, list):
                logger.error(f"Unexpected programs format: {type(programs)}")
                return []
            
            all_programs.extend(programs)
            
            has_next = data.get("hasNext", False)
            current_page = data.get("currentPage", 1)
            total_pages = data.get("totalPages", 1)
            total_count = data.get("count", 0)
            
            logger.info(
                f"📄 Page 1 Fetched | Programs: {len(programs)} | "
                f"Total available: {total_count} | Pages: {total_pages} | Has next: {has_next}"
            )
            
            max_pages = min(total_pages, 5)
            
            successful_pages = 0
            
            if next and has_next and current_page < max_pages:
                pages_to_fetch = list(range(current_page + 1, min(max_pages + 1, total_pages + 1)))
                logger.info(
                    f"🔄 Fetching additional pages in parallel | Pages: {len(pages_to_fetch)} | "
                    f"Range: {current_page + 1} to {pages_to_fetch[-1] if pages_to_fetch else current_page}"
                )
                
                async def fetch_page_async(page_num: int) -> t.Tuple[int, t.Optional[t.Dict]]:
                    """Fetch a single page asynchronously"""
                    try:
                        page_params = params.copy()
                        page_params["page"] = page_num
                        result = await asyncio.to_thread(
                            self.api.get,
                            KarmaAPIRoutes.REGISTRY,
                            params=page_params
                        )
                        return page_num, result
                    except Exception as e:
                        logger.warning(
                            f"⚠️  Page Fetch Failed | Page: {page_num}/{max_pages} | "
                            f"Error: {str(e)[:200]}"
                        )
                        return page_num, None
                
                async def fetch_all_pages():
                    """Fetch all pages concurrently"""
                    tasks = [fetch_page_async(page_num) for page_num in pages_to_fetch]
                    return await asyncio.gather(*tasks, return_exceptions=False)
                
                try:
                    loop = asyncio.get_running_loop()
                    import concurrent.futures
                    def run_in_thread():
                        new_loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(new_loop)
                        try:
                            return new_loop.run_until_complete(fetch_all_pages())
                        finally:
                            new_loop.close()
                    
                    with concurrent.futures.ThreadPoolExecutor() as executor:
                        future = executor.submit(run_in_thread)
                        page_results = future.result()
                except RuntimeError:
                    page_results = asyncio.run(fetch_all_pages())
                
                successful_pages = 0
                for page_num, result in page_results:
                    if result and isinstance(result, dict):
                        programs = result.get("programs", [])
                        if isinstance(programs, list):
                            all_programs.extend(programs)
                            successful_pages += 1
                            logger.debug(
                                f"📄 Page {page_num} Processed | Programs: {len(programs)} | "
                                f"Running total: {len(all_programs)}"
                            )
                
                logger.info(
                    f"✅ Parallel Fetch Complete | Successful pages: {successful_pages}/{len(pages_to_fetch)}"
                )
            
            elapsed = time.time() - start_time
            logger.info(
                f"✅ Fetch Complete | Platform: KarmaHQ | "
                f"Total grants fetched: {len(all_programs)} | "
                f"Pages processed: {min(current_page + (successful_pages if has_next else 0), max_pages)}/{total_pages} | "
                f"Duration: {elapsed:.2f}s"
            )
            self.raw_resource_data = all_programs
            return all_programs
            
        except Exception as e:
            elapsed = time.time() - start_time
            error_type = type(e).__name__
            logger.error(
                f"❌ Fetch Failed | Platform: KarmaHQ | Error type: {error_type} | "
                f"Duration: {elapsed:.2f}s | Details: {str(e)[:300]}"
            )
            raise

    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        """Remove grants that already exist in the database."""
        if not self.raw_resource_data:
            logger.warning("No raw data to filter")
            return []
        
        platform_ids = []
        program_id_to_program = {}
        
        for program in self.raw_resource_data:
            platform_id = program.get("programId")
            if platform_id:
                # Convert to string for database compatibility
                str_platform_id = str(platform_id)
                platform_ids.append(str_platform_id)
                program_id_to_program[str_platform_id] = program
            else:
                logger.debug(f"Skipping program without programId: {program.get('name', 'Unknown')}")
        
        if not platform_ids:
            logger.warning(
                f"⚠️  No Valid IDs | Platform: karma | "
                f"Raw data count: {len(self.raw_resource_data)} | Valid IDs: 0"
            )
            return []
        
        logger.debug(
            f"🔍 Duplicate Check Starting | Platform: karma | "
            f"Checking {len(platform_ids)} platform IDs against database"
        )
        
        existing_opportunities = await self.opportunity_repository.get_by_platform_name_and_multiple_platform_ids(
            self.platform_name,
            platform_ids
        )
        
        existing_platform_ids = {opp.platform_id for opp in existing_opportunities}
        
        filtered_data = []
        for platform_id, program in program_id_to_program.items():
            if platform_id in existing_platform_ids:
                logger.debug(f"Removing existing opportunity: {program.get('name', platform_id)}")
            else:
                logger.debug(f"New opportunity found: {program.get('name', platform_id)}")
                filtered_data.append(program)
        
        removed_count = len(existing_platform_ids)
        self.raw_resource_data = filtered_data
        
        duplicate_rate = (removed_count / len(platform_ids)) * 100 if platform_ids else 0
        logger.info(
            f"✅ Duplicate Check Complete | Platform: karma | "
            f"Total checked: {len(platform_ids)} | Existing: {removed_count} ({duplicate_rate:.1f}%) | "
            f"New grants: {len(filtered_data)} | Status: Ready for processing"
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

    def _is_valid_program(self, program: t.Dict) -> bool:
        """
        Private check to eliminate invalid programs.
        Checks for valid status and application links to avoid 404s.
        """
        if not program.get("isValid", True):
            return False
            
        metadata = program.get("metadata", {})
        if metadata.get("status") and metadata.get("status").lower() != "active":
            return False
            
        social_links = metadata.get("socialLinks", {})
        grants_site = social_links.get("grantsSite", "").strip() if social_links.get("grantsSite") else ""
        website = metadata.get("website", "").strip() if metadata.get("website") else ""
        org_website = social_links.get("orgWebsite", "").strip() if social_links.get("orgWebsite") else ""

        # Drop programs that do not have any valid link to apply/read more 
        if not grants_site and not website and not org_website:
            return False
            
        return True

    def _pre_process_cleanup(self, mapped_data: dict) -> dict:
        """Remove unnecessary data to reduce LLM token usage."""
        if "platform_raw" in mapped_data:
            keys_to_remove = [
                "_id",
                "chainID",
                "isOnKarma",
                "bugBounty",
                "platformsUsed",
                "type",
                "communityRef",
                "projectTwitter",
                "grantsToDate",
                "amountDistributedToDate",
                "programBudget",
                "maxGrantSize",
                "minGrantSize",
                "logoImg",
                "bannerImg",
                "shortDescription",
                "isValid",
                "createdAt",
                "updatedAt"
            ]
            raw = mapped_data["platform_raw"]
            if isinstance(raw, dict):
                for key in keys_to_remove:
                    raw.pop(key, None)
                    if "metadata" in raw and isinstance(raw["metadata"], dict):
                        raw["metadata"].pop(key, None)
        return mapped_data

    @property
    def resource_data(self) -> t.List[t.Dict]:
        """Transform raw grant data into opportunity format."""
        if not self.raw_resource_data:
            logger.warning("No raw data available for processing")
            return []

        try:
            processed: list[dict] = []
            skipped_invalid = 0
            
            logger.debug(
                f"🔄 Transforming Data | Platform: karma | "
                f"Grants to transform: {len(self.raw_resource_data)}"
            )
            
            for program in self.raw_resource_data:
                try:
                    if not self._is_valid_program(program):
                        skipped_invalid += 1
                        logger.debug(
                            f"⏭️  Skipped Invalid/Inactive/Missing Links | ID: {program.get('programId')}"
                        )
                        continue

                    # Validate with Pydantic model
                    try:
                        KarmaProgram(**program)
                    except Exception as model_exc:
                        logger.warning(f"Failed to parse Karma Program as Pydantic model: {model_exc}")
                        asyncio.create_task(ScraperMonitor.notify_schema_change_warning(
                            platform=self.platform_name,
                            endpoint="KARMA_REGISTRY",
                            error=str(model_exc)
                        ))
                    
                    opportunity_dict = map_karma_grant_to_opportunity(program)
                    opportunity_dict = self._pre_process_cleanup(opportunity_dict)
                    processed.append(opportunity_dict)
                    
                except Exception as exc:
                    program_id = program.get('programId', 'unknown')
                    logger.warning(
                        f"⚠️  Transform Failed | Platform: karma | ID: {program_id} | "
                        f"Error: {str(exc)[:200]}"
                    )
                    continue

            success_rate = (len(processed) / len(self.raw_resource_data)) * 100 if self.raw_resource_data else 0
            logger.info(
                f"✅ Transformation Complete | Platform: karma | "
                f"Successfully transformed: {len(processed)} | "
                f"Skipped invalid: {skipped_invalid} | "
                f"Failed: {len(self.raw_resource_data) - len(processed) - skipped_invalid} | "
                f"Success rate: {success_rate:.1f}%"
            )
            return processed
            
        except Exception as e:
            error_type = type(e).__name__
            logger.error(
                f"❌ Transformation Error | Platform: karma | Error type: {error_type} | "
                f"Programs attempted: {len(self.raw_resource_data)} | "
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
                    f"⚠️  Slug Generation Failed (edge case) | Platform: karma | Opportunity ID: {opportunity.id} | Title: {opportunity.title} | "
                    f"Slug: {slug_candidate} | Try count: {try_count}"
                )
                slug_candidate = f"opportunity-{str(uuid.uuid4())[:8]}"
                break
            
        opportunity.slug = slug_candidate
        used_slugs.add(slug_candidate)

        return slug_candidate
