from fastapi import APIRouter, HTTPException, Query, Request
from fastapi_restful.cbv import cbv
from starlette.responses import Response

from app.core.logging import logger
from app.core.rate_limit import public_rate_limit
from app.service.stats.data import StatsService
from app.schemas.stats import PublicOpportunitiesStatsSchema
from app.type_defs.base import BackendAPIResponse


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
    @public_rate_limit(requests=60, period=60)  # Public stats - high limit
    async def get_public_opportunities_stats(
        self,
        request: Request,
        response: Response,
        currency: str = Query(default="USD", description="Currency code for total opportunity value (e.g., USD, INR, EUR)")
    ):
        """
        Get public statistics about opportunities.
        
        This endpoint provides:
        - Total opportunity value: Sum of all reward amounts converted to the specified currency
        - Opportunity listed: Total count of active opportunities
        
        This endpoint is public and does not require authentication.
        Results are cached to improve performance.
        
        Args:
            currency: Target currency code (default: USD)
            
        Returns:
            BackendAPIResponse with PublicOpportunitiesStatsSchema containing:
                - total_opportunity_value: Object with symbol and amount
                - opportunity_listed: Integer count of active opportunities
        """
        logger.info(f"Public opportunities stats requested for currency: {currency}")
        
        try:
            stats_data = await self.stats_service.get_public_opportunities_stats(currency)
            
            # Convert to schema
            stats_schema = PublicOpportunitiesStatsSchema(**stats_data)
            
            logger.info(
                f"Successfully retrieved public opportunities stats - "
                f"Total value: {stats_schema.total_opportunity_value.symbol}{stats_schema.total_opportunity_value.amount:,.2f}, "
                f"Count: {stats_schema.opportunity_listed}"
            )
            
            return BackendAPIResponse[PublicOpportunitiesStatsSchema](
                success=True,
                message="Public opportunities statistics retrieved successfully",
                data=stats_schema
            )
        except ValueError as e:
            # Currency validation error - return 400 Bad Request
            logger.warning(f"Invalid currency requested: {currency} - {e}")
            raise HTTPException(
                status_code=400,
                detail=str(e)
            )
        except Exception as e:
            logger.error(f"Error retrieving public opportunities stats: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error retrieving public opportunities statistics: {e}"
            )
