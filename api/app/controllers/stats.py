from fastapi import APIRouter, HTTPException, Query, Request, Depends
from fastapi_restful.cbv import cbv
from starlette.responses import Response

from sqlalchemy.ext.asyncio import AsyncSession
from infra.postgres import get_db
from app.core.logging import logger
from app.core.rate_limit import public_rate_limit
from app.service.stats.data import StatsService
from app.core.cache import cached
from shared.schemas.stats import PublicOpportunitiesStatsSchema
from app.type_defs.base import BackendAPIResponse
from infra.config import config


stats_router = APIRouter()


@cbv(stats_router)
class StatsController:
    def __init__(self):
        self.stats_service = StatsService()

    @stats_router.get(
        "/public/opportunities",
        response_model=BackendAPIResponse[PublicOpportunitiesStatsSchema],
        status_code=200
    )
    @public_rate_limit(requests=60, period=60)
    @cached(ttl=config.STATS_CACHE_TTL, key_prefix="stats:public")
    async def get_public_opportunities_stats(
        self,
        request: Request,
        response: Response,
        currency: str = Query(default="USD", description="Currency code for total opportunity value"),
        db: AsyncSession = Depends(get_db)
    ):
        """Get public statistics about opportunities."""
        logger.info(f"Public opportunities stats requested for currency: {currency}")
        try:
            stats_data = await self.stats_service.get_public_opportunities_stats(currency, session=db)
            stats_schema = PublicOpportunitiesStatsSchema(**stats_data)
            return BackendAPIResponse[PublicOpportunitiesStatsSchema](
                success=True,
                message="Public opportunities statistics retrieved successfully",
                data=stats_schema
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            logger.error(f"Error retrieving public opportunities stats: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
