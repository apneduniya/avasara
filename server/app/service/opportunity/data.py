from typing import List

from app.schemas.opportunity import OpportunitySchema
from app.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.repository.opportunity import OpportunityRepository
from app.core.logging import logger


class OpportunityService:
    """
    Service class for managing opportunity data.
    """

    def __init__(self):
        self.opportunity_repository = OpportunityRepository()
        logger.debug("Initialized OpportunityService")

    async def save(self, opportunity: OpportunitySchema):
        """
        Save an opportunity to the database.

        Args:
            opportunity (OpportunitySchema): The opportunity to save.

        Returns:
            OpportunitySchema: The saved opportunity.
        """
        logger.info(f"OpportunityService: Saving opportunity '{opportunity.title}' from platform: {opportunity.platform_name}")
        logger.debug(f"Opportunity details - type: {opportunity.opportunity_type}, location: {opportunity.location}, compensation: {opportunity.compensation}")
        
        try:
            await self.opportunity_repository.save(opportunity.to_orm())
            logger.info(f"OpportunityService: Successfully saved opportunity '{opportunity.title}'")
        except Exception as e:
            logger.error(f"OpportunityService: Error saving opportunity '{opportunity.title}': {e}", exc_info=True)
            raise

    async def save_multiple(self, opportunities: List[OpportunitySchema]):
        """
        Save a list of opportunities to the database.
        """
        logger.info(f"OpportunityService: Saving {len(opportunities)} opportunities")
        logger.debug(f"OpportunityService: Opportunities: {opportunities}")
        try:
            orm_opportunities = [opportunity.to_orm() for opportunity in opportunities]
            await self.opportunity_repository.save_multiple(orm_opportunities)
            logger.info(f"OpportunityService: Successfully saved {len(opportunities)} opportunities")
        except Exception as e:
            logger.error(f"OpportunityService: Error saving {len(opportunities)} opportunities: {e}", exc_info=True)
            raise
    
    async def get_paged_opportunities(self, pageable: PageRequestSchema) -> PageResponseSchema[OpportunitySchema]:
        """
        Get a paginated list of opportunities.
        """
        logger.debug(f"OpportunityService: Getting paged opportunities - page: {pageable.page}, size: {pageable.size}")
        
        try:
            opportunities, total_count = await self.opportunity_repository.get_paged_items(pageable, {})
            logger.debug(f"OpportunityService: Retrieved {len(opportunities)} opportunities out of {total_count} total")
            
            opportunities_schema_list = []
            for opportunity in opportunities:
                try:
                    schema = OpportunitySchema(
                        id=opportunity.id,
                        title=opportunity.title,
                        description=opportunity.description,
                        platform_name=opportunity.platform_name,
                        deadline=opportunity.deadline,
                        key_skills=opportunity.key_skills.split(",") if opportunity.key_skills else [],
                        opportunity_type=opportunity.opportunity_type,
                        location=opportunity.location,
                        compensation=opportunity.compensation,
                        know_more_link=opportunity.know_more_link,
                        platform_id=opportunity.platform_id,
                        created_at=opportunity.created_at,
                        updated_at=opportunity.updated_at
                    )
                    opportunities_schema_list.append(schema)
                except Exception as e:
                    logger.warning(f"OpportunityService: Error converting opportunity {opportunity.id} to schema: {e}")
                    continue

            total_pages = (total_count + pageable.size - 1) // pageable.size
            logger.info(f"OpportunityService: Successfully retrieved {len(opportunities_schema_list)} opportunities for page {pageable.page}")
            
            return PageResponseSchema[OpportunitySchema](
                data=opportunities_schema_list,
                total_count=total_count,
                page_size=pageable.size,
                total_pages=total_pages
            )
        except Exception as e:
            logger.error(f"OpportunityService: Error getting paged opportunities: {e}", exc_info=True)
            raise