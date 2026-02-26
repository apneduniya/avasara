import typing as t
import time
import uuid

from app.core.logging import logger
from app.repository.opportunity import OpportunityRepository
from app.repository.users_profile import UserProfileRepository
from app.core.resource_hub import ResourceHub
from app.core.api import APIService
from app.platforms.luma.helper.mapper import LumaCalendarMapper
from app.platforms.luma.routes import LumaAPIRoutes
from shared.schemas.opportunity import OpportunitySchema
from shared.utils.slug import generate_slug

from app.platforms.luma.models import CalendarEntry, LumaEventDetailsResponse
from app.service.monitoring import ScraperMonitor
import asyncio


class LumaNearbyResourceHub(ResourceHub):
    """Resource hub for fetching Luma events via the nearby/discover API."""

    def __init__(self):
        self.api = APIService(
            service_name="luma_nearby",
            base_url=LumaAPIRoutes.BASE,
            max_requests_per_minute=60,
            retry_attempts=3,
            retry_backoff_factor=2.0,
        )
        self.raw_resource_data = []
        self.opportunity_repository = OpportunityRepository()
        self.user_profile_repository = UserProfileRepository()
        self.platform_name = "luma"
        self.locations: t.Set[t.Tuple[float, float]] = set()

        logger.info(
            f"🎯 Luma Nearby Platform Initialized | "
            f"Platform: {self.platform_name} | Interval: {60 * 60 * 24 * 1}s (1 day) | "
            f"API: {LumaAPIRoutes.BASE}"
        )

    @property
    def interval_time(self) -> int:
        return 60 * 60 * 24 * 1  # 1 day

    def _pre_fetch(self) -> t.Set[t.Tuple[float, float]]:
        """Pre-fetch unique user locations from database (synchronous)."""
        try:
            self.locations = self.user_profile_repository.get_unique_locations_sync()
            logger.info(
                f"🌍 Pre-fetch: Found {len(self.locations)} unique locations from user profiles."
            )
            return self.locations
        except Exception as e:
            logger.error(f"Failed to fetch user locations: {e}")
            self.locations = set()
            return set()

    def fetch(self) -> t.List[t.Dict]:
        start_time = time.time()
        locations = self._pre_fetch()
        
        if not locations:
            logger.warning("⚠️ No locations to fetch events for. Skipping fetch.")
            return []

        try:
            logger.info(
                f"📥 Fetching Events | Platform: Luma Nearby | "
                f"Locations: {len(locations)} | Period: future"
            )
            collected: list[dict] = []
            seen_ids: set[str] = set()

            for idx, (lat, lng) in enumerate(locations, 1):
                try:
                    params = {
                        "latitude": lat,
                        "longitude": lng,
                    }
                    data = self.api.get(LumaAPIRoutes.DISCOVER_EVENTS, params=params)

                    if not isinstance(data, dict):
                        logger.error(
                            f"❌ Invalid Response Format | Platform: Luma Nearby | "
                            f"Location: {lat},{lng} ({idx}/{len(locations)}) | "
                            f"Expected: dict | Got: {type(data).__name__}"
                        )
                        continue

                    entries = data.get("entries", [])
                    if not isinstance(entries, list):
                        logger.error(
                            f"❌ Invalid Entries Format | Platform: Luma Nearby | "
                            f"Location: {lat},{lng} | Expected: list | Got: {type(entries).__name__}"
                        )
                        continue

                    # Deduplicate entries based on api_id
                    unique_entries = []
                    for entry in entries:
                        # Extract ID similar to remove_existing_opportunities logic
                        event = entry.get("event", {}) or {}
                        api_id = event.get("api_id") or entry.get("api_id")
                        
                        if api_id:
                            if api_id not in seen_ids:
                                seen_ids.add(api_id)
                                unique_entries.append(entry)
                        else:
                            # Keep items without ID as we can't check for duplicates
                            # unique_entries.append(entry)
                            logger.warning(f"Skipped item without ID: {entry}")

                    logger.info(
                        f"📄 Location Fetched | Platform: Luma Nearby | "
                        f"Progress: {idx}/{len(locations)} | Location: {lat},{lng} | "
                        f"Events: {len(unique_entries)} (New Unique)"
                    )

                    collected.extend(unique_entries)
                except Exception as exc:
                    logger.error(
                        f"❌ Location Fetch Failed | Platform: Luma Nearby | "
                        f"Location: {lat},{lng} ({idx}/{len(locations)}) | "
                        f"Error: {str(exc)[:200]}"
                    )
                    continue

            elapsed = time.time() - start_time
            logger.info(
                f"✅ Fetch Complete | Platform: Luma Nearby | "
                f"Total events fetched: {len(collected)} | "
                f"Locations processed: {len(locations)} | Duration: {elapsed:.2f}s"
            )
            self.raw_resource_data = collected
            return collected
        except Exception as e:
            elapsed = time.time() - start_time
            error_type = type(e).__name__
            logger.error(
                f"❌ Fetch Failed | Platform: Luma Nearby | Error type: {error_type} | "
                f"Duration: {elapsed:.2f}s | Details: {str(e)[:300]}"
            )
            raise

    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        """Remove events that already exist in the database."""
        if not self.raw_resource_data:
            logger.warning(
                f"⚠️  No Raw Data | Platform: {self.platform_name} | "
                f"Status: Nothing to filter"
            )
            return []

        platform_ids = []
        item_id_to_item = {}
        items_without_id = []

        for item in self.raw_resource_data:
            # Handle both dict and model object if necessary, though raw_resource_data usually dicts here
            item_dict = item if isinstance(item, dict) else (item.model_dump() if hasattr(item, 'model_dump') else item.__dict__)
            
            # Extract ID carefully
            event = item_dict.get("event", {}) or {}
            platform_id = event.get("api_id") or item_dict.get("api_id")
            
            if platform_id:
                platform_ids.append(platform_id)
                item_id_to_item[platform_id] = item
            else:
                logger.debug("⏭️  Skipped (no ID) | Cannot check for duplicates")
                items_without_id.append(item)

        if not platform_ids:
            logger.warning(
                f"⚠️  No Valid IDs | Platform: {self.platform_name} | "
                f"Raw data count: {len(self.raw_resource_data)} | Valid IDs: 0 | "
                f"Items without ID: {len(items_without_id)}"
            )
            return items_without_id

        logger.debug(
            f"🔍 Duplicate Check Starting | Platform: {self.platform_name} | "
            f"Checking {len(platform_ids)} platform IDs against database | "
            f"Items without ID: {len(items_without_id)} (will be included)"
        )

        existing_opportunities = await self.opportunity_repository.get_by_platform_name_and_multiple_platform_ids(
            self.platform_name,
            platform_ids
        )

        existing_platform_ids = {opp.platform_id for opp in existing_opportunities}

        filtered_data = []
        for platform_id, item in item_id_to_item.items():
            if platform_id in existing_platform_ids:
                pass  # filtered out
            else:
                filtered_data.append(item)

        filtered_data.extend(items_without_id)

        removed_count = len(existing_platform_ids)
        self.raw_resource_data = filtered_data

        duplicate_rate = (removed_count / len(platform_ids)) * 100 if platform_ids else 0
        logger.info(
            f"✅ Duplicate Check Complete | Platform: {self.platform_name} | "
            f"Total checked: {len(platform_ids)} | Existing: {removed_count} ({duplicate_rate:.1f}%) | "
            f"New events: {len(filtered_data)} (includes {len(items_without_id)} without IDs) | "
            f"Status: Ready for processing"
        )
        return self.raw_resource_data

    async def post_process_opportunities(self, opportunities: t.List[OpportunitySchema]) -> t.List[OpportunitySchema]:
        """
        Post-process opportunities after generation.
        Ensures each opportunity has a unique, SEO-friendly slug.
        Extracts latitude and longitude from raw resource data.
        Uses cover image as company logo if available.
        """
        resource_by_platform_id: dict[str, dict] = {}
        for resource in self.raw_resource_data:
            if isinstance(resource, dict):
                event = resource.get("event", {}) or {}
                platform_id = event.get("api_id") or resource.get("api_id")
                if platform_id:
                    resource_by_platform_id[platform_id] = resource
        
        used_slugs: set[str] = set()
        for opportunity in opportunities:
            # Generate slug
            slug = await self._generate_slug(opportunity, used_slugs)
            opportunity.slug = slug
            used_slugs.add(slug)
            
            # Post-process using raw resource data
            if opportunity.platform_id and opportunity.platform_id in resource_by_platform_id:
                raw_resource = resource_by_platform_id[opportunity.platform_id]
                event = raw_resource.get("event", {}) or {}

                # Use cover image as company logo if available
                calendar = raw_resource.get("calendar", {}) or {}
                cover_image = event.get("cover_url") or \
                             event.get("cover_image_url") or \
                             calendar.get("cover_image_url") or \
                             raw_resource.get("cover_url") or \
                             raw_resource.get("cover_image_url")
                
                if cover_image:
                    opportunity.company_logo = cover_image
            
                latitude, longitude = LumaCalendarMapper._extract_coordinates_from_dict(
                    event,
                    raw_resource
                )
                if latitude and longitude:
                    opportunity.latitude = latitude
                    opportunity.longitude = longitude
                    logger.debug(f"Extracted coordinates for {opportunity.title}: lat={latitude}, lng={longitude}")
            
        return opportunities

    def _pre_process_cleanup(self, mapped_data: dict) -> dict:
        """Remove unnecessary data to reduce LLM token usage."""
        keys_to_remove = [
            "platform_raw",
            "geo",
            "hosts",
            "calendar_id",
            "visibility",
            "waitlist_enabled",
            "approval_required",
            "price",
            "max_price",
            "spots_remaining",
            "is_sold_out",
            "is_free"
        ]
        for key in keys_to_remove:
            mapped_data.pop(key, None)
        return mapped_data

    @property
    def resource_data(self) -> list[dict]:
        if not self.raw_resource_data:
            logger.warning(
                f"⚠️  No Raw Data | Platform: {self.platform_name} | "
                f"Status: Nothing to process"
            )
            return []

        try:
            processed: list[dict] = []
            failed_count = 0

            logger.debug(
                f"🔄 Transforming Data | Platform: {self.platform_name} | "
                f"Events to transform: {len(self.raw_resource_data)}"
            )

            for entry in self.raw_resource_data:
                try:
                    mapped = None
                    # Try to parse as Pydantic model first for better type safety
                    if isinstance(entry, dict):
                        try:
                            # CalendarEntry supports loose dicts if fields match
                            entry_model = CalendarEntry(**entry)
                            mapped = LumaCalendarMapper.map_entry_to_opportunity(entry_model)
                        except Exception as model_exc:
                            # Fallback to dict-based mapping
                            logger.warning(f"Failed to parse as Pydantic model: {model_exc}")
                            
                            event_id = entry.get("event", {}).get("api_id") or entry.get("api_id")
                            asyncio.create_task(ScraperMonitor.notify_schema_change_warning(
                                platform=self.platform_name,
                                endpoint="DISCOVER_EVENTS",
                                error=str(model_exc)
                            ))
                            
                            mapped = LumaCalendarMapper.map_dict_to_opportunity(entry)
                    elif hasattr(entry, 'event'):
                        mapped = LumaCalendarMapper.map_entry_to_opportunity(entry)
                    else:
                        # Unknown type, try dict mapper
                        mapped = LumaCalendarMapper.map_dict_to_opportunity(entry if isinstance(entry, dict) else {})
                    
                    if mapped:
                        mapped = self._pre_process_cleanup(mapped)
                        
                        event_id = mapped.get("platform_id")
                        if event_id:
                            try:
                                details_data = self.api.get(LumaAPIRoutes.GET_EVENT_DETAILS, params={"event_api_id": event_id})
                                if isinstance(details_data, dict):
                                    details_model = LumaEventDetailsResponse(**details_data)
                                    desc_text = details_model.get_description_text()
                                    if desc_text:
                                        mapped["description"] = f"{mapped.get('description', '')}\n\n{desc_text}".strip()
                                    
                                    if details_model.has_available_ticket_types is not None:
                                        mapped["has_available_ticket_types"] = details_model.has_available_ticket_types
                                    if details_model.guest_count is not None:
                                        mapped["guest_count"] = details_model.guest_count
                                    if details_model.ticket_count is not None:
                                        mapped["ticket_count"] = details_model.ticket_count
                            except Exception as detail_exc:
                                logger.warning(f"⚠️  Event Detail Fetch Failed | Platform: {self.platform_name} | ID: {event_id} | Error: {str(detail_exc)[:200]}")
                                asyncio.create_task(ScraperMonitor.notify_schema_change_warning(
                                    platform=self.platform_name,
                                    endpoint="GET_EVENT_DETAILS",
                                    error=str(detail_exc)
                                ))
                                
                        # print(mapped)
                        processed.append(mapped)
                except Exception as exc:
                    failed_count += 1
                    event_id = "unknown"
                    if isinstance(entry, dict):
                         event_id = entry.get("event", {}).get("api_id") or entry.get("api_id")
                    logger.warning(
                        f"⚠️  Transform Failed | Platform: {self.platform_name} | ID: {event_id} | "
                        f"Error: {str(exc)[:200]}"
                    )
                    continue

            success_rate = (len(processed) / len(self.raw_resource_data)) * 100 if self.raw_resource_data else 0
            logger.info(
                f"✅ Transformation Complete | Platform: {self.platform_name} | "
                f"Successfully transformed: {len(processed)} | "
                f"Failed: {failed_count} | "
                f"Success rate: {success_rate:.1f}%"
            )
            return processed
        except Exception as e:
            error_type = type(e).__name__
            logger.error(
                f"❌ Transformation Error | Platform: {self.platform_name} | Error type: {error_type} | "
                f"Events attempted: {len(self.raw_resource_data)} | "
                f"Details: {str(e)[:300]}"
            )
            return []

    async def _generate_slug(self, opportunity: OpportunitySchema, used_slugs: set[str] | None = None) -> str:
        """
        Generate a unique slug for an opportunity.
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
                    f"⚠️  Slug Generation Failed (edge case) | Platform: {self.platform_name} | Opportunity ID: {opportunity.id} | Title: {opportunity.title} | "
                    f"Slug: {slug_candidate} | Try count: {try_count}"
                )
                slug_candidate = f"opportunity-{str(uuid.uuid4())[:8]}"
                break
            
        opportunity.slug = slug_candidate
        used_slugs.add(slug_candidate)

        return slug_candidate
