from typing import List, Literal
import typing as t
import asyncio
import math
import time

from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.opportunity import OpportunitySchema
from shared.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.repository.opportunity import OpportunityRepository
from app.core.logging import logger
from infra.currency.converter import CurrencyConverter
from shared.utils.currency import CurrencyFormatter
from app.service.users.profile import UsersProfileService
from shared.utils.slug import generate_slug
from infra.config import config

# Type alias for deadline filter
DeadlineType = Literal['day', 'week', 'month', 'year']


class OpportunityService:
    """
    Service class for basic opportunity data operations.
    Focused on CRUD and data retrieval only.
    """

    def __init__(self):
        self.opportunity_repository = OpportunityRepository()
        self.users_profile_service = UsersProfileService()
        logger.debug("Initialized OpportunityService")

    def _orm_to_schema(self, opportunity: t.Any) -> OpportunitySchema:
        """Convert ORM object to OpportunitySchema using from_orm_entity."""
        return OpportunitySchema.from_orm_entity(opportunity)

    async def get(
        self,
        slug_or_id: str | int,
        session: AsyncSession | None = None
    ) -> OpportunitySchema | None:
        """
        Get an opportunity by slug or ID.

        Tries to find by slug first, then falls back to lookup by ID (for backward compatibility).
        Returns None if not found.
        """
        opportunity = await self.opportunity_repository.get_by_slug(str(slug_or_id), session=session)
        if not opportunity:
            try:
                opportunity = await self.opportunity_repository.get_by_id(int(slug_or_id), session=session)
            except (ValueError, TypeError):
                opportunity = None
        if opportunity:
            return self._orm_to_schema(opportunity)
        return None

    async def save(self, opportunity: OpportunitySchema):
        """Save an opportunity to the database."""
        logger.info(f"Saving opportunity '{opportunity.title}' from platform: {opportunity.platform_name}")
        
        try:
            # Generate slug if not provided
            if not opportunity.slug:
                opportunity.slug = generate_slug(opportunity.title)
            
            # Save to repository
            saved_opportunity = await self.opportunity_repository.save(OpportunitySchema.to_orm(opportunity))
            logger.info(f"Successfully saved opportunity with ID: {saved_opportunity.id}")
            return saved_opportunity
            
        except Exception as e:
            logger.error(f"Error saving opportunity '{opportunity.title}': {e}", exc_info=True)
            raise

    async def save_multiple(self, opportunities: List[OpportunitySchema]):
        """Save multiple opportunities to the database."""
        logger.info(f"Saving {len(opportunities)} opportunities")
        
        saved_opportunities = []
        for opportunity in opportunities:
            try:
                saved = await self.save(opportunity)
                saved_opportunities.append(saved)
            except Exception as e:
                logger.warning(f"Failed to save opportunity '{opportunity.title}': {e}")
                continue
        
        logger.info(f"Successfully saved {len(saved_opportunities)}/{len(opportunities)} opportunities")
        return saved_opportunities

    async def get_paged_opportunities(
        self,
        pageable: PageRequestSchema,
        preferred_currency: str | None = None,
        deadline: Literal['day', 'week', 'month', 'year'] | None = None,
        expired: bool = False,
        type_category: str | None = None,
        user_id: str | None = None,
        session: AsyncSession | None = None
    ) -> PageResponseSchema[OpportunitySchema]:
        """Get a paginated list of opportunities."""
        logger.debug(f"Getting paged opportunities - page: {pageable.page}, size: {pageable.size}")
        
        try:
            # Get user's preferred currency if needed
            effective_currency = await self._get_effective_currency(
                user_id, preferred_currency, session
            )
            
            # Fetch opportunities from repository
            if deadline or expired or type_category:
                opportunities, total_count = await self.opportunity_repository.get_paged_items_with_filters(
                    pageable, deadline, expired, type_category, session=session
                )
            else:
                opportunities, total_count = await self.opportunity_repository.get_paged_items(
                    pageable, {}, session=session
                )
            
            # Convert to schemas
            opportunities_schema_list = []
            for opportunity in opportunities:
                try:
                    schema = self._orm_to_schema(opportunity)
                    opportunities_schema_list.append(schema)
                except Exception as e:
                    logger.warning(f"Error converting opportunity {opportunity.id} to schema: {e}")
                    continue
            
            # Convert currency
            opportunities_schema_list = await self._convert_and_format_opportunities(
                opportunities_schema_list, effective_currency
            )
            
            # Calculate pagination
            page_size = pageable.size or 25
            total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0
            
            logger.info(f"Returning {len(opportunities_schema_list)} opportunities")
            
            return PageResponseSchema[OpportunitySchema](
                data=opportunities_schema_list,
                total_count=total_count,
                page_size=page_size,
                total_pages=total_pages
            )
                
        except Exception as e:
            logger.error(f"Error getting paged opportunities: {e}", exc_info=True)
            raise

    async def _get_effective_currency(
        self,
        user_id: str | None,
        preferred_currency: str | None,
        session: AsyncSession | None = None
    ) -> str:
        """Get effective currency with fallback logic."""
        # Priority 1: Explicit currency parameter
        if preferred_currency:
            return preferred_currency.lower().strip()
        
        # Priority 2: User's profile preference
        if user_id:
            try:
                profile = await self.users_profile_service.get_user_profile(user_id, session=session)
                if profile.preferred_currency:
                    return profile.preferred_currency.lower().strip()
            except Exception as e:
                logger.debug(f"Could not fetch user profile for currency preference: {e}")
        
        # Priority 3: Default to USD
        return "usd"

    async def _convert_and_format_opportunities(
        self,
        opportunities: List[OpportunitySchema],
        target_currency: str
    ) -> List[OpportunitySchema]:
        """Convert reward amounts to target currency and format display string."""
        if not opportunities:
            return opportunities
        
        target_currency = target_currency.lower().strip()
        converter = CurrencyConverter()
        formatter = CurrencyFormatter()
        
        logger.debug(f"Converting {len(opportunities)} opportunities to {target_currency.upper()}")
        
        # Process each opportunity
        for opp in opportunities:
            if opp.reward_amount and opp.currency:
                source_currency = opp.currency.lower().strip()
                
                if source_currency == target_currency:
                    # Same currency - no conversion needed
                    opp.formatted_reward_amount = formatter.format_amount(
                        opp.reward_amount, opp.currency
                    )
                else:
                    # Convert currency
                    try:
                        converted_amount = await converter.convert(
                            opp.reward_amount, source_currency, target_currency
                        )
                        opp.formatted_reward_amount = formatter.format_with_conversion(
                            opp.reward_amount, opp.currency, converted_amount, target_currency
                        )
                    except Exception as e:
                        logger.warning(f"Currency conversion failed for opportunity '{opp.title}': {e}")
                        opp.formatted_reward_amount = formatter.format_amount(
                            opp.reward_amount, opp.currency
                        )
            else:
                opp.formatted_reward_amount = None
        
        return opportunities
