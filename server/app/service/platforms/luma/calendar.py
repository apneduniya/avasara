import typing as t

from app.core.logging import logger
from app.config.platforms.luma import get_luma_calendar_ids
from app.repository.opportunity import OpportunityRepository
from app.service.core.resource_hub import ResourceHub
from app.service.core.api import APIService
from app.service.platforms.luma.helper.mapper import map_luma_calendar_entry_to_opportunity
from app.service.platforms.luma.routes import LumaAPIRoutes


class LumaCalendarResourceHub(ResourceHub):
    """
    Resource hub for fetching Luma events via the calendar get-items API.
    """

    def __init__(self):
        self.api = APIService(
            service_name="luma_calendar",
            base_url=LumaAPIRoutes.BASE,
            max_requests_per_minute=60,
            retry_attempts=3,
            retry_backoff_factor=2.0,
        )
        self.raw_resource_data = []
        self.opportunity_repository = OpportunityRepository()
        self.platform_name = "luma"
        self.calendar_ids = get_luma_calendar_ids()

        logger.info("Initialized LumaCalendarResourceHub")

    @property
    def interval_time(self) -> int:
        return 60 * 60 * 24  # 1 day

    def fetch(self) -> t.List[t.Dict]:
        try:
            logger.info("Fetching Luma calendar events")
            collected: list[dict] = []

            for calendar_id in self.calendar_ids:
                try:
                    params = {
                        "calendar_api_id": calendar_id,
                        "pagination_limit": 20,
                        "period": "future",
                    }
                    data = self.api.get(LumaAPIRoutes.CALENDAR_ITEMS, params=params)
                    
                    if not isinstance(data, dict):
                        logger.error(f"Unexpected response format: {type(data)}")
                        continue

                    entries = data.get("entries", [])
                    if not isinstance(entries, list):
                        logger.error(f"Unexpected entries format: {type(entries)}")
                        continue

                    logger.info(f"Found {len(entries)} entries for calendar {calendar_id}")
                    
                    for entry in entries:
                        entry["calendar_api_id"] = calendar_id
                    collected.extend(entries)
                except Exception as exc:
                    logger.error(f"Error fetching calendar {calendar_id}: {exc}")
                    continue

            logger.info(f"Found {len(collected)} total Luma calendar events")
            self.raw_resource_data = collected
            return collected
        except Exception as e:
            logger.error(f"Error fetching Luma calendar events: {e}")
            raise

    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        count = 0
        filtered_data = []
        
        for item in self.raw_resource_data:
            platform_id = (item.get("event") or {}).get("api_id") or item.get("api_id")
            if not platform_id:
                logger.debug("Skipping entry without platform_id")
                filtered_data.append(item)
                continue

            opportunity = await self.opportunity_repository.get_by_platform_name_and_platform_id(
                self.platform_name,
                platform_id,
            )
            if opportunity:
                logger.debug(f"Removing existing opportunity: {platform_id}")
                count += 1
            else:
                logger.debug(f"No existing opportunity found: {platform_id}")
                filtered_data.append(item)
        
        self.raw_resource_data = filtered_data
        logger.info(f"Removed {count} existing opportunities from the list")
        return self.raw_resource_data

    @property
    def resource_data(self) -> t.List[t.Dict]:
        if not self.raw_resource_data:
            logger.warning("No raw data available for processing")
            return []

        try:
            processed: list[dict] = []
            for entry in self.raw_resource_data:
                try:
                    processed.append(map_luma_calendar_entry_to_opportunity(entry))
                except Exception as exc:
                    logger.error(f"Failed to map Luma entry: {exc}")
                    continue

            logger.debug(f"Processed {len(processed)} Luma calendar events")
            return processed
        except Exception as e:
            logger.error(f"Error processing Luma calendar events: {e}")
            return []

