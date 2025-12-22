import typing as t
import time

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

        logger.info(
            f"🎯 Luma Platform Initialized | "
            f"Platform: luma | Interval: {60 * 60 * 24}s (24 hours) | "
            f"Calendars: {len(self.calendar_ids)} | API: {LumaAPIRoutes.BASE}"
        )

    @property
    def interval_time(self) -> int:
        return 60 * 60 * 24  # 1 day

    def fetch(self) -> t.List[t.Dict]:
        start_time = time.time()
        try:
            logger.info(
                f"📥 Fetching Events | Platform: Luma | "
                f"Calendars: {len(self.calendar_ids)} | Limit: 20/calendar | Period: future"
            )
            collected: list[dict] = []

            for idx, calendar_id in enumerate(self.calendar_ids, 1):
                try:
                    params = {
                        "calendar_api_id": calendar_id,
                        "pagination_limit": 20,
                        "period": "future",
                    }
                    data = self.api.get(LumaAPIRoutes.CALENDAR_ITEMS, params=params)

                    if not isinstance(data, dict):
                        logger.error(
                            f"❌ Invalid Response Format | Platform: Luma | "
                            f"Calendar: {calendar_id} ({idx}/{len(self.calendar_ids)}) | "
                            f"Expected: dict | Got: {type(data).__name__}"
                        )
                        continue

                    entries = data.get("entries", [])
                    if not isinstance(entries, list):
                        logger.error(
                            f"❌ Invalid Entries Format | Platform: Luma | "
                            f"Calendar: {calendar_id} | Expected: list | Got: {type(entries).__name__}"
                        )
                        continue

                    logger.info(
                        f"📄 Calendar Fetched | Platform: Luma | "
                        f"Progress: {idx}/{len(self.calendar_ids)} | Calendar: {calendar_id} | "
                        f"Events: {len(entries)}"
                    )

                    for entry in entries:
                        entry["calendar_api_id"] = calendar_id
                    collected.extend(entries)
                except Exception as exc:
                    logger.error(
                        f"❌ Calendar Fetch Failed | Platform: Luma | "
                        f"Calendar: {calendar_id} ({idx}/{len(self.calendar_ids)}) | "
                        f"Error: {str(exc)[:200]}"
                    )
                    continue

            elapsed = time.time() - start_time
            logger.info(
                f"✅ Fetch Complete | Platform: Luma | "
                f"Total events fetched: {len(collected)} | "
                f"Calendars processed: {len(self.calendar_ids)} | Duration: {elapsed:.2f}s"
            )
            self.raw_resource_data = collected
            return collected
        except Exception as e:
            elapsed = time.time() - start_time
            error_type = type(e).__name__
            logger.error(
                f"❌ Fetch Failed | Platform: Luma | Error type: {error_type} | "
                f"Duration: {elapsed:.2f}s | Details: {str(e)[:300]}"
            )
            raise

    async def remove_existing_opportunities(self) -> t.List[t.Dict]:
        """
        Remove events that already exist in the database using batch query optimization.

        Returns:
            Filtered list of new events
        """
        if not self.raw_resource_data:
            logger.warning(
                f"⚠️  No Raw Data | Platform: luma | "
                f"Status: Nothing to filter"
            )
            return []

        # Extract all platform IDs from raw data
        platform_ids = []
        item_id_to_item = {}
        items_without_id = []

        for item in self.raw_resource_data:
            platform_id = (item.get("event") or {}).get("api_id") or item.get("api_id")
            if platform_id:
                platform_ids.append(platform_id)
                item_id_to_item[platform_id] = item
            else:
                logger.debug("⏭️  Skipped (no ID) | Cannot check for duplicates")
                items_without_id.append(item)

        if not platform_ids:
            logger.warning(
                f"⚠️  No Valid IDs | Platform: luma | "
                f"Raw data count: {len(self.raw_resource_data)} | Valid IDs: 0 | "
                f"Items without ID: {len(items_without_id)}"
            )
            # Return items without IDs if any
            return items_without_id

        logger.debug(
            f"🔍 Duplicate Check Starting | Platform: luma | "
            f"Checking {len(platform_ids)} platform IDs against database | "
            f"Items without ID: {len(items_without_id)} (will be included)"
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
                logger.debug(f"Removing existing opportunity: {platform_id}")
            else:
                logger.debug(f"No existing opportunity found: {platform_id}")
                filtered_data.append(item)

        # Add items without IDs (they can't be duplicates since they can't be tracked)
        filtered_data.extend(items_without_id)

        removed_count = len(existing_platform_ids)
        self.raw_resource_data = filtered_data

        duplicate_rate = (removed_count / len(platform_ids)) * 100 if platform_ids else 0
        logger.info(
            f"✅ Duplicate Check Complete | Platform: luma | "
            f"Total checked: {len(platform_ids)} | Existing: {removed_count} ({duplicate_rate:.1f}%) | "
            f"New events: {len(filtered_data)} (includes {len(items_without_id)} without IDs) | "
            f"Status: Ready for processing"
        )
        return self.raw_resource_data

    @property
    def resource_data(self) -> t.List[t.Dict]:
        if not self.raw_resource_data:
            logger.warning(
                f"⚠️  No Raw Data | Platform: luma | "
                f"Status: Nothing to process"
            )
            return []

        try:
            processed: list[dict] = []
            failed_count = 0

            logger.debug(
                f"🔄 Transforming Data | Platform: luma | "
                f"Events to transform: {len(self.raw_resource_data)}"
            )

            for entry in self.raw_resource_data:
                try:
                    processed.append(map_luma_calendar_entry_to_opportunity(entry))
                except Exception as exc:
                    failed_count += 1
                    event_id = (entry.get("event") or {}).get("api_id") or entry.get("api_id", "unknown")
                    logger.warning(
                        f"⚠️  Transform Failed | Platform: luma | ID: {event_id} | "
                        f"Error: {str(exc)[:200]}"
                    )
                    continue

            success_rate = (len(processed) / len(self.raw_resource_data)) * 100 if self.raw_resource_data else 0
            logger.info(
                f"✅ Transformation Complete | Platform: luma | "
                f"Successfully transformed: {len(processed)} | "
                f"Failed: {failed_count} | "
                f"Success rate: {success_rate:.1f}%"
            )
            return processed
        except Exception as e:
            error_type = type(e).__name__
            logger.error(
                f"❌ Transformation Error | Platform: luma | Error type: {error_type} | "
                f"Events attempted: {len(self.raw_resource_data)} | "
                f"Details: {str(e)[:300]}"
            )
            return []


if __name__ == "__main__":
    import asyncio
    from dotenv import load_dotenv

    from app.service.opportunity.data import OpportunityService
    from app.helpers.json import pretty_json

    load_dotenv()

    async def main():
        try:
            opportunity_service = OpportunityService()
            luma_calendar = LumaCalendarResourceHub()

            # Fetch and remove existing opportunities
            luma_calendar.fetch()
            await luma_calendar.remove_existing_opportunities()

            # Generate opportunities
            opportunities = await luma_calendar.generate_opportunity()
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

    asyncio.run(main())


