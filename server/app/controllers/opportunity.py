import typing as t

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.service.opportunity.data import OpportunityService
from app.types.base import BackendAPIResponse
from app.models.opportunity import Opportunity as OpportunitySchema


opportunity_router = APIRouter()


@cbv(opportunity_router)
class OpportunityController:
    def __init__(self):
        self.opportunity_service = OpportunityService()

    @opportunity_router.get("/", response_model=BackendAPIResponse[PageResponseSchema[OpportunitySchema]])
    async def get_opportunities(self, pageable: PageRequestSchema = Depends(PageRequestSchema)):
        """
        Get a paginated list of opportunities.
        """
        logger.info(f"Fetching opportunities - page: {pageable.page}, size: {pageable.size}, sort: {pageable.sort}, direction: {pageable.direction}")
        
        try:
            logger.debug(f"Calling opportunity service with pageable parameters")
            data = await self.opportunity_service.get_paged_opportunities(pageable)
            logger.info(f"Successfully fetched {data.total_count} total opportunities, returning {len(data.data)} items for page {pageable.page}")
            logger.debug(f"Total pages: {data.total_pages}, page size: {data.page_size}")

            return BackendAPIResponse[PageResponseSchema[OpportunitySchema]](
                success=True,
                message="Opportunities fetched successfully",
                data=data
            )
        except Exception as e:
            logger.error(f"Unexpected error fetching opportunities with params {pageable.model_dump()}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Error fetching opportunities: {e}"
            )
    
