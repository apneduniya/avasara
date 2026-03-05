import asyncio
import time
import typing as t
import uuid

from app.core.api import APIService
from app.core.logging import logger
from app.core.resource_hub import ResourceHub
from app.platforms.firstdollar.helper.mapper import map_firstdollar_bounty_to_opportunity
from app.platforms.firstdollar.models import FirstDollarBountiesResponse, FirstDollarBounty
from app.platforms.firstdollar.routes import FirstDollarAPIRoutes
from app.repository.opportunity import OpportunityRepository
from app.service.monitoring import ScraperMonitor
from app.utils.text_normalizer import normalize_description_text
from shared.schemas.opportunity import OpportunitySchema
from shared.utils.slug import generate_slug


class FirstDollarBountiesResourceHub(ResourceHub):
    """Resource hub for FirstDollar bounties."""

    def __init__(self):
        self.api = APIService(
            service_name="firstdollar_bounties",
            base_url=FirstDollarAPIRoutes.BASE,
            max_requests_per_minute=60,
            retry_attempts=3,
            retry_backoff_factor=2.0,
        )
        self.raw_resource_data: list[dict[str, t.Any]] = []
        self.opportunity_repository = OpportunityRepository()
        self.platform_name = "firstdollar"

        logger.info(
            f"🎯 FirstDollar Platform Initialized | "
            f"Platform: {self.platform_name} | Interval: {60 * 60 * 6}s (6 hours) | "
            f"API: {FirstDollarAPIRoutes.BASE.value}"
        )

    @property
    def interval_time(self) -> int:
        return 60 * 60 * 6  # 6 hours

    def fetch(self, limit: int = 50, offset: int = 0) -> list[dict[str, t.Any]]:
        start_time = time.time()
        try:
            logger.info(
                f"📥 Fetching Bounties | Platform: FirstDollar | "
                f"Endpoint: {FirstDollarAPIRoutes.BOUNTIES.value} | Limit: {limit} | Offset: {offset}"
            )
            params = {"limit": limit, "offset": offset}
            response_data = self.api.get(FirstDollarAPIRoutes.BOUNTIES, params=params)

            parsed = FirstDollarBountiesResponse(**response_data)
            bounties = [item.model_dump(by_alias=True) for item in parsed.data]

            elapsed = time.time() - start_time
            logger.info(
                f"✅ Fetch Complete | Platform: FirstDollar | "
                f"Total bounties fetched: {len(bounties)} | Duration: {elapsed:.2f}s"
            )
            self.raw_resource_data = bounties
            return bounties
        except Exception as e:
            asyncio.create_task(ScraperMonitor.notify_schema_change_warning(
                platform=self.platform_name,
                endpoint="BOUNTIES",
                error=str(e),
            ))
            elapsed = time.time() - start_time
            logger.error(
                f"❌ Fetch Failed | Platform: FirstDollar | Error type: {type(e).__name__} | "
                f"Duration: {elapsed:.2f}s | Details: {str(e)[:300]}"
            )
            raise

    async def remove_existing_opportunities(self) -> list[dict[str, t.Any]]:
        """Remove bounties that already exist in the database."""
        if not self.raw_resource_data:
            logger.warning("⚠️  No Raw Data | Platform: firstdollar | Status: Nothing to filter")
            return []

        platform_ids: list[str] = []
        item_id_to_item: dict[str, dict[str, t.Any]] = {}

        for item in self.raw_resource_data:
            platform_id = item.get("id")
            if platform_id:
                str_platform_id = str(platform_id)
                platform_ids.append(str_platform_id)
                item_id_to_item[str_platform_id] = item

        if not platform_ids:
            logger.warning(
                f"⚠️  No Valid IDs | Platform: firstdollar | Raw data count: {len(self.raw_resource_data)}"
            )
            return []

        existing_opportunities = await self.opportunity_repository.get_by_platform_name_and_multiple_platform_ids(
            self.platform_name,
            platform_ids,
        )
        existing_platform_ids = {opp.platform_id for opp in existing_opportunities}

        filtered_data = [
            item for pid, item in item_id_to_item.items()
            if pid not in existing_platform_ids
        ]
        self.raw_resource_data = filtered_data

        logger.info(
            f"✅ Duplicate Check Complete | Platform: firstdollar | "
            f"Total checked: {len(platform_ids)} | Existing: {len(existing_platform_ids)} | "
            f"New bounties: {len(filtered_data)}"
        )
        return self.raw_resource_data

    async def post_process_opportunities(self, opportunities: list[OpportunitySchema]) -> list[OpportunitySchema]:
        used_slugs: set[str] = set()
        for opportunity in opportunities:
            opportunity.slug = await self._generate_slug(opportunity, used_slugs)
            used_slugs.add(opportunity.slug)
            lat, lon = self._normalize_coordinates(opportunity.latitude, opportunity.longitude)
            opportunity.latitude = lat
            opportunity.longitude = lon

        opportunities = await self._populate_lat_long(opportunities)

        for opportunity in opportunities:
            lat, lon = self._normalize_coordinates(opportunity.latitude, opportunity.longitude)
            opportunity.latitude = lat
            opportunity.longitude = lon

        return opportunities

    def _is_valid_bounty(self, bounty: dict[str, t.Any]) -> bool:
        """Eliminate records that are not published."""
        status = str(bounty.get("status", "")).strip().lower()
        if status != "published":
            return False

        if not bounty.get("id") or not bounty.get("title"):
            return False

        return True

    def _pre_process_cleanup(self, mapped_data: dict[str, t.Any]) -> dict[str, t.Any]:
        """Remove unnecessary fields before sending payload to the LLM."""
        raw = mapped_data.get("platform_raw")
        if isinstance(raw, dict):
            keys_to_remove = [
                "creatorId",
                "companyId",
                "difficulty",
                "estimatedTime",
                "prizeDistribution",
                "paymentMethod",
                "paymentTokenAddress",
                "paymentTokenIcon",
                "paymentTokenDecimals",
                "applicationDeadline",
                "reviewPeriodDays",
                "isFeatured",
                "viewCount",
                "applicationCount",
                "createdAt",
                "updatedAt",
                "publishedAt",
                "contractAddress",
                "visibility",
                "participants",
                "submissionType",
                "prizeType",
                "topSubmissionsCount",
                "bountySkills",
                "_count",
                "bountyApplications",
            ]
            for key in keys_to_remove:
                raw.pop(key, None)

        return mapped_data

    @property
    def resource_data(self) -> list[dict[str, t.Any]]:
        if not self.raw_resource_data:
            logger.warning("⚠️  No Raw Data | Platform: firstdollar | Status: Nothing to process")
            return []

        processed: list[dict[str, t.Any]] = []
        skipped_invalid = 0
        failed = 0

        for item in self.raw_resource_data:
            try:
                if not self._is_valid_bounty(item):
                    skipped_invalid += 1
                    continue

                try:
                    FirstDollarBounty(**item)
                except Exception as model_exc:
                    logger.warning(f"Failed to parse FirstDollar bounty as Pydantic model: {model_exc}")
                    asyncio.create_task(ScraperMonitor.notify_schema_change_warning(
                        platform=self.platform_name,
                        endpoint="BOUNTY_ITEM",
                        error=str(model_exc),
                    ))

                mapped = map_firstdollar_bounty_to_opportunity(item)
                if mapped.get("description"):
                    mapped["description"] = normalize_description_text(mapped["description"])
                mapped = self._pre_process_cleanup(mapped)
                processed.append(mapped)
            except Exception as exc:
                failed += 1
                logger.warning(
                    f"⚠️  Transform Failed | Platform: firstdollar | ID: {item.get('id', 'unknown')} | "
                    f"Error: {str(exc)[:200]}"
                )

        logger.info(
            f"✅ Transformation Complete | Platform: firstdollar | "
            f"Successfully transformed: {len(processed)} | Skipped invalid: {skipped_invalid} | Failed: {failed}"
        )
        return processed

    def _normalize_coordinates(
        self,
        latitude: t.Optional[str],
        longitude: t.Optional[str],
    ) -> tuple[t.Optional[str], t.Optional[str]]:
        """Validate lat/long range and normalize to strings."""
        if latitude is None or longitude is None:
            return None, None
        try:
            lat = float(latitude)
            lon = float(longitude)
        except (TypeError, ValueError):
            return None, None

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return None, None
        return str(lat), str(lon)

    async def _generate_slug(
        self,
        opportunity: OpportunitySchema,
        used_slugs: set[str] | None = None,
    ) -> str:
        """Generate a unique, SEO-friendly slug."""
        if used_slugs is None:
            used_slugs = set()

        max_length = 60
        base = opportunity.title or ""
        slug_candidate = generate_slug(base, max_length=max_length)

        try_count = 0
        base_slug = slug_candidate
        used_candidates = {slug_candidate}
        while (
            slug_candidate in used_slugs
            or not slug_candidate
            or not await self.opportunity_repository.is_slug_available(slug_candidate)
        ):
            counter = try_count + 1
            candidate = f"{base_slug}-{counter}"
            if len(candidate) > max_length:
                base_slug = base_slug[:max_length - len(f"-{counter}")]
                candidate = f"{base_slug}-{counter}"

            while candidate in used_candidates and counter < 1000:
                counter += 1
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
