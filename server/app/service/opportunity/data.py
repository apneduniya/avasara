from typing import List, Optional

from app.schemas.opportunity import OpportunitySchema
from app.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.repository.opportunity import OpportunityRepository
from app.core.logging import logger
from app.utils.currency_converter import CurrencyConverter
from app.utils.currency_formatter import CurrencyFormatter
from app.service.opportunity.ranker import OpportunityRanker


class OpportunityService:
    """
    Service class for managing opportunity data.
    """

    def __init__(self):
        self.opportunity_repository = OpportunityRepository()
        self.ranker = OpportunityRanker()
        logger.debug("Initialized OpportunityService with OpportunityRanker")

    async def save(self, opportunity: OpportunitySchema):
        """
        Save an opportunity to the database.

        Args:
            opportunity (OpportunitySchema): The opportunity to save.

        Returns:
            OpportunitySchema: The saved opportunity.
        """
        logger.info(f"OpportunityService: Saving opportunity '{opportunity.title}' from platform: {opportunity.platform_name}")
        logger.debug(f"Opportunity details - type: {opportunity.opportunity_type}, location: {opportunity.location}")
        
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
    
    async def get_paged_opportunities(
        self,
        pageable: PageRequestSchema,
        preferred_currency: str = "USD",
        deadline: Optional[str] = None,
        expired: bool = False,
    ) -> PageResponseSchema[OpportunitySchema]:
        """
        Get a paginated list of opportunities.
        """
        logger.debug(
            f"OpportunityService: Getting paged opportunities - page: {pageable.page}, "
            f"size: {pageable.size}, deadline filter: {deadline}, expired: {expired}"
        )
        
        try:
            # When a deadline filter or expired flag is provided, use the specialised repository method.
            if deadline or expired:
                opportunities, total_count = await self.opportunity_repository.get_paged_items_with_deadline(
                    pageable,
                    deadline,
                    expired,
                )
            else:
                # Backwards-compatible behaviour: no deadline/expiry filtering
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
                        company_name=opportunity.company_name,
                        company_logo=opportunity.company_logo,
                        deadline=opportunity.deadline,
                        key_skills=[skill.strip() for skill in opportunity.key_skills.split(",")] if opportunity.key_skills else [],
                        opportunity_type=opportunity.opportunity_type,
                        location=opportunity.location,
                        reward_amount=opportunity.reward_amount,
                        currency=opportunity.currency,
                        know_more_link=opportunity.know_more_link,
                        platform_id=opportunity.platform_id,
                        exclusive=opportunity.exclusive,
                        active=opportunity.active,
                        is_verified=opportunity.is_verified,
                        is_featured=opportunity.is_featured,
                        created_at=opportunity.created_at,
                        updated_at=opportunity.updated_at
                    )
                    opportunities_schema_list.append(schema)
                except Exception as e:
                    logger.warning(f"OpportunityService: Error converting opportunity {opportunity.id} to schema: {e}")
                    continue

            total_pages = (total_count + pageable.size - 1) // pageable.size
            logger.info(f"OpportunityService: Successfully retrieved {len(opportunities_schema_list)} opportunities for page {pageable.page}")
            
            # Convert and format currency amounts
            opportunities_schema_list = await self._convert_and_format_opportunities(
                opportunities_schema_list, 
                preferred_currency
            )
            
            return PageResponseSchema[OpportunitySchema](
                data=opportunities_schema_list,
                total_count=total_count,
                page_size=pageable.size,
                total_pages=total_pages
            )
        except Exception as e:
            logger.error(f"OpportunityService: Error getting paged opportunities: {e}", exc_info=True)
            raise

    async def get_opportunities_for_user(
        self,
        user_skills: List[str],
        pageable: PageRequestSchema,
        preferred_currency: str = "USD",
        deadline: Optional[str] = None,
        expired: bool = False,
        type_category: Optional[str] = None,
    ) -> PageResponseSchema[OpportunitySchema]:
        """
        Get opportunities that match the user's skills.
        
        Args:
            user_skills (List[str]): List of user's key skills
            pageable (PageRequestSchema): Pagination parameters
            preferred_currency: User's preferred currency
            deadline: Optional deadline window: 'day', 'week', 'month', 'year'
            expired: If True, return only expired opportunities
            type_category: Optional category filter: 'bounties', 'projects', 'grants', 'events'
            
        Returns:
            PageResponseSchema[OpportunitySchema]: Paginated opportunities matching user skills
        """
        logger.info(f"OpportunityService: Getting opportunities for user with skills: {user_skills}")
        logger.debug(
            f"Pagination - page: {pageable.page}, size: {pageable.size}, "
            f"deadline filter: {deadline}, expired: {expired}, type_category: {type_category}"
        )
        
        if not user_skills:
            logger.warning("No user skills provided, returning empty result")
            return PageResponseSchema[OpportunitySchema](
                data=[],
                total_count=0,
                page_size=pageable.size,
                total_pages=0
            )
        
        try:
            if deadline or expired or type_category:
                opportunities, total_count = await self.opportunity_repository.get_opportunities_by_skills_and_deadline(
                    user_skills,
                    pageable,
                    deadline,
                    expired,
                    type_category,
                )
            else:
                opportunities, total_count = await self.opportunity_repository.get_opportunities_by_skills(
                    user_skills,
                    pageable,
                    expired,
                    type_category,
                )
            
            opportunities_schema_list = []
            for opportunity in opportunities:
                try:
                    schema = OpportunitySchema(
                        id=opportunity.id,
                        title=opportunity.title,
                        description=opportunity.description,
                        platform_name=opportunity.platform_name,
                        company_name=opportunity.company_name,
                        company_logo=opportunity.company_logo,
                        deadline=opportunity.deadline,
                        reward_amount=opportunity.reward_amount,
                        currency=opportunity.currency,
                        key_skills=[skill.strip() for skill in opportunity.key_skills.split(",")] if opportunity.key_skills else [],
                        opportunity_type=opportunity.opportunity_type,
                        location=opportunity.location,
                        know_more_link=opportunity.know_more_link,
                        platform_id=opportunity.platform_id,
                        exclusive=opportunity.exclusive,
                        active=opportunity.active,
                        is_verified=opportunity.is_verified,
                        is_featured=opportunity.is_featured,
                        created_at=opportunity.created_at,
                        updated_at=opportunity.updated_at
                    )
                    opportunities_schema_list.append(schema)
                except Exception as e:
                    logger.warning(f"OpportunityService: Error converting opportunity {opportunity.id} to schema: {e}")
                    continue
            
            total_pages = (total_count + pageable.size - 1) // pageable.size
            logger.info(f"OpportunityService: Found {len(opportunities_schema_list)} opportunities matching user skills out of {total_count} total")
            
            # Rank opportunities by relevance (before currency conversion for accurate reward scoring)
            logger.info("Applying personalization ranking algorithm")
            opportunities_schema_list = self.ranker.rank_opportunities(
                opportunities_schema_list,
                user_skills
            )
            logger.info(f"Ranking complete - opportunities sorted by relevance")
            
            # Convert and format currency amounts
            opportunities_schema_list = await self._convert_and_format_opportunities(
                opportunities_schema_list, 
                preferred_currency
            )
            
            return PageResponseSchema[OpportunitySchema](
                data=opportunities_schema_list,
                total_count=total_count,
                page_size=pageable.size,
                total_pages=total_pages
            )
                
        except Exception as e:
            logger.error(f"OpportunityService: Error getting opportunities for user with skills {user_skills}: {e}", exc_info=True)
            raise
    
    async def _convert_and_format_opportunities(
        self,
        opportunities: List[OpportunitySchema],
        target_currency: str
    ) -> List[OpportunitySchema]:
        """
        Convert reward amounts to target currency and format display string.
        
        Args:
            opportunities: List of opportunity schemas
            target_currency: User's preferred currency (e.g., 'USD', 'INR')
        
        Returns:
            Opportunities with converted amounts and formatted_reward_amount set
        """
        if not opportunities:
            return opportunities
        
        # Normalize target currency to lowercase (API uses lowercase)
        target_currency = target_currency.lower().strip()
        
        converter = CurrencyConverter()
        formatter = CurrencyFormatter()
        
        logger.debug(f"Converting {len(opportunities)} opportunities to {target_currency.upper()}")
        
        for opp in opportunities:
            if opp.reward_amount and opp.currency:
                try:
                    # Convert amount
                    converted_amount = await converter.convert(
                        opp.reward_amount, 
                        opp.currency, 
                        target_currency
                    )
                    
                    # Format display string
                    opp.formatted_reward_amount = formatter.format_with_conversion(
                        opp.reward_amount,
                        opp.currency,
                        converted_amount,
                        target_currency
                    )
                    
                    logger.debug(f"Formatted opportunity '{opp.title[:30]}...': {opp.formatted_reward_amount}")
                    
                except Exception as e:
                    logger.warning(f"Currency conversion failed for opportunity '{opp.title}': {e}")
                    # Fallback to original format
                    opp.formatted_reward_amount = formatter.format_amount(
                        opp.reward_amount, 
                        opp.currency
                    )
            else:
                opp.formatted_reward_amount = None
        
        logger.info(f"Successfully converted and formatted {len(opportunities)} opportunities")
        return opportunities