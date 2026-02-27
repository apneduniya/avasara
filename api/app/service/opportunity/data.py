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
from app.service.user_interaction import UserInteractionService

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
        self.interaction_service = UserInteractionService()
        logger.debug("Initialized OpportunityService")

    def _orm_to_schema(self, opportunity: t.Any) -> OpportunitySchema:
        """Convert ORM object to OpportunitySchema using from_orm_entity."""
        return OpportunitySchema.from_orm_entity(opportunity)

    async def get(
        self,
        slug_or_id: str | int,
        user_id: str | None = None,
        session: AsyncSession | None = None
    ) -> OpportunitySchema | None:
        """Get an opportunity by slug or ID with efficient lookups."""
        opportunity_orm = None
        slug_str = str(slug_or_id)
        
        # Fast-path: ID lookup
        if slug_str.isnumeric():
            opportunity_orm = await self.opportunity_repository.get_by_id(int(slug_or_id), session=session)

        # Path 2: Exact slug
        if not opportunity_orm:
            opportunity_orm = await self.opportunity_repository.get_by_slug(slug_str, session=session)
            
        # Path 3: Intelligent title fallback
        if not opportunity_orm:
            opportunity_orm = await self.opportunity_repository.get_by_generated_slug(slug_str, session=session)

        if not opportunity_orm:
            return None

        # Data processing
        schema = self._orm_to_schema(opportunity_orm)
        effective_currency = await self._get_effective_currency(user_id, None, session) if user_id else "usd"
        
        formatted = await self._convert_and_format_opportunities([schema], effective_currency)
        
        # Populate interaction status if user_id is provided
        if user_id:
            await self._populate_user_interactions(formatted, user_id, session)
            
        return formatted[0]

    async def get_multiple(
        self,
        ids: List[int],
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """Fetch multiple opportunities by their IDs and convert to schemas."""
        if not ids:
            return []
            
        opportunities = await self.opportunity_repository.get_by_ids(ids, session=session)
        return [self._orm_to_schema(opp) for opp in opportunities]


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
            
            # Populate interaction status if user_id is provided
            if user_id:
                await self._populate_user_interactions(opportunities_schema_list, user_id, session)
            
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

        # Pre-fetch all unique source currencies in parallel (avoids N sequential API calls)
        unique_currencies = {
            opp.currency.lower().strip()
            for opp in opportunities
            if opp.reward_amount and opp.currency
        } - {target_currency}
        if unique_currencies:
            await asyncio.gather(*[
                converter.get_exchange_rate(c, target_currency)
                for c in unique_currencies
            ])

        for opp in opportunities:
            if opp.reward_amount and opp.currency:
                source_currency = opp.currency.lower().strip()
                if source_currency == target_currency:
                    opp.formatted_reward_amount = formatter.format_amount(
                        opp.reward_amount, opp.currency
                    )
                else:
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

    async def _populate_user_interactions(
        self,
        opportunities: List[OpportunitySchema],
        user_id: str,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """Fetch and populate user interaction status for a list of opportunities."""
        if not opportunities or not user_id:
            return opportunities
            
        try:
            opportunity_ids = [str(opp.id) for opp in opportunities if opp.id]
            if not opportunity_ids:
                return opportunities
                
            interactions = await self.interaction_service.get_user_interactions_for_opportunities(
                user_id=user_id,
                opportunity_ids=opportunity_ids,
                session=session
            )
            
            for opp in opportunities:
                opp_id_str = str(opp.id)
                if opp_id_str in interactions:
                    interaction_data = interactions[opp_id_str]
                    opp.user_interaction = t.cast(t.Any, interaction_data.get("interaction_type"))
                    opp.user_dislike_reason = t.cast(t.Any, interaction_data.get("dislike_reason"))
                    opp.is_bookmarked = t.cast(t.Any, interaction_data.get("is_bookmarked"))
                    
            return opportunities
        except Exception as e:
            logger.error(f"Error populating user interactions: {e}")
            return opportunities
            
    async def get_bookmarked_opportunities(
        self,
        user_id: str,
        pageable: PageRequestSchema,
        expired: bool | None = None,
        preferred_currency: str | None = None,
        session: AsyncSession | None = None
    ) -> PageResponseSchema[OpportunitySchema]:
        """Get paginated list of opportunities bookmarked by the user."""
        logger.debug(f"Getting bookmarked opportunities for user {user_id} - page: {pageable.page}, size: {pageable.size}")
        
        try:
            # Get effective currency
            effective_currency = await self._get_effective_currency(
                user_id, preferred_currency, session
            )
            
            # Fetch from repository
            opportunities, total_count = await self.opportunity_repository.get_bookmarked_opportunities(
                user_id=user_id,
                pageable=pageable,
                expired=expired,
                session=session
            )
            
            # Convert to schemas
            opportunities_schema_list = [self._orm_to_schema(opp) for opp in opportunities]
            
            # Convert currency
            opportunities_schema_list = await self._convert_and_format_opportunities(
                opportunities_schema_list, effective_currency
            )
            
            # Populate interaction status (they are all 'bookmarked', but this ensures the schema is full)
            await self._populate_user_interactions(opportunities_schema_list, user_id, session)
            
            # Calculate pagination
            page_size = pageable.size or 25
            total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0
            
            return PageResponseSchema[OpportunitySchema](
                data=opportunities_schema_list,
                total_count=total_count,
                page_size=page_size,
                total_pages=total_pages
            )
        except Exception as e:
            logger.error(f"Error getting bookmarked opportunities for user {user_id}: {e}", exc_info=True)
            raise

    async def search_opportunities(
        self,
        pageable: PageRequestSchema,
        query: str | None = None,
        location: str | None = None,
        remote_only: bool = False,
        min_reward: float | None = None,
        max_reward: float | None = None,
        skills: List[str] | None = None,
        type_category: str | None = None,
        deadline: DeadlineType | None = None,
        expired: bool = False,
        sort_by: Literal['relevance', 'trending', 'newest', 'deadline'] = "relevance",
        preferred_currency: str | None = None,
        user_id: str | None = None,
        session: AsyncSession | None = None
    ) -> PageResponseSchema[OpportunitySchema]:
        """Search opportunities with advanced filters and ranking."""
        logger.debug(f"Searching opportunities - page: {pageable.page}, query: {query}")
        
        try:
            # 1. Get effective currency
            effective_currency = await self._get_effective_currency(
                user_id, preferred_currency, session
            )
            
            # 2. Fetch from repository
            opportunities, total_count = await self.opportunity_repository.search_paged_items(
                pageable=pageable,
                query=query,
                location=location,
                remote_only=remote_only,
                min_reward=min_reward,
                max_reward=max_reward,
                skills=skills,
                type_category=type_category,
                deadline_keyword=deadline,
                expired=expired,
                sort_by=sort_by,
                session=session
            )
            
            # 3. Convert to schemas
            opportunities_schema_list = [self._orm_to_schema(opp) for opp in opportunities]
            
            # 4. Convert currency
            opportunities_schema_list = await self._convert_and_format_opportunities(
                opportunities_schema_list, effective_currency
            )
            
            # 5. Populate interaction status if user is authenticated
            if user_id:
                await self._populate_user_interactions(opportunities_schema_list, user_id, session)
            
            # 6. Pagination
            page_size = pageable.size or 25
            total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0
            
            return PageResponseSchema[OpportunitySchema](
                data=opportunities_schema_list,
                total_count=total_count,
                page_size=page_size,
                total_pages=total_pages
            )
        except Exception as e:
            logger.error(f"Error searching opportunities: {e}", exc_info=True)
            raise
