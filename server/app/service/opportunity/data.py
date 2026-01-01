from typing import List, Optional, Dict, Set, Tuple
import asyncio
from collections import defaultdict
import math
import time

from app.repository.core.session import get_db_session

from app.schemas.opportunity import OpportunitySchema
from app.models.core.pageable import PageRequestSchema, PageResponseSchema
from app.repository.opportunity import OpportunityRepository
from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from app.core.logging import logger
from app.utils.currency_converter import CurrencyConverter
from app.utils.currency_formatter import CurrencyFormatter
from app.service.opportunity.ranker import OpportunityRanker
from app.service.opportunity.cold_start import ColdStartService
from app.service.opportunity.filter.location import LocationFilter
from app.service.users.profile import UsersProfileService, UserProfileNotFoundError
from app.config.settings import config
from app.utils.opportunity_link import get_custom_opportunity_link


class OpportunityService:
    """
    Service class for managing opportunity data.
    """

    def __init__(self):
        self.opportunity_repository = OpportunityRepository()
        self.interaction_repository = UserOpportunityInteractionRepository()
        self.ranker = OpportunityRanker()
        self.cold_start_service = ColdStartService()
        self.users_profile_service = UsersProfileService()
        logger.debug("Initialized OpportunityService with OpportunityRanker and ColdStartService")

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
            orm = opportunity.to_orm()
            
            # Generate slug if not already set
            if not orm.slug:
                from app.utils.slug import generate_slug
                base_slug = generate_slug(opportunity.title)
                
                # Check for uniqueness and add suffix if needed
                existing = await self.opportunity_repository.get_by_slug(base_slug)
                if existing and existing.id != orm.id:
                    # Slug exists, generate unique one
                    counter = 1
                    while existing:
                        new_slug = f"{base_slug}-{counter}"
                        existing = await self.opportunity_repository.get_by_slug(new_slug)
                        if existing and existing.id == orm.id:
                            break
                        if not existing:
                            base_slug = new_slug
                            break
                        counter += 1
                    else:
                        base_slug = f"{base_slug}-{counter}"
                
                orm.slug = base_slug
                logger.debug(f"Generated slug '{orm.slug}' for opportunity '{opportunity.title}'")
            
            await self.opportunity_repository.save(orm)
            logger.info(f"OpportunityService: Successfully saved opportunity '{opportunity.title}' with slug '{orm.slug}'")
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
        type_category: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> PageResponseSchema[OpportunitySchema]:
        """
        Get a paginated list of opportunities.
        """
        logger.debug(
            f"OpportunityService: Getting paged opportunities - page: {pageable.page}, "
            f"size: {pageable.size}, deadline filter: {deadline}, expired: {expired}, type: {type_category}"
        )
        
        try:
            # When any filter is provided, use the specialised repository method.
            if deadline or expired or type_category:
                opportunities, total_count = await self.opportunity_repository.get_paged_items_with_filters(
                    pageable,
                    deadline,
                    expired,
                    type_category,
                )
            else:
                # Backwards-compatible behaviour: no filtering
                opportunities, total_count = await self.opportunity_repository.get_paged_items(pageable, {})
            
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
                        know_more_link=get_custom_opportunity_link(opportunity_id=opportunity.id, title=opportunity.title, slug=opportunity.slug or ""),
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
            
            # Fetch user interactions if user_id is provided
            if user_id:
                try:
                    interactions_start = time.time()
                    opportunity_ids = [str(opp.id) for opp in opportunities_schema_list]
                    interactions = await self.interaction_repository.get_user_interactions_for_opportunities(
                        user_id,
                        opportunity_ids
                    )
                    interactions_time = time.time() - interactions_start
                    
                    # Add interaction state to each opportunity
                    for opp in opportunities_schema_list:
                        interaction = interactions.get(str(opp.id))
                        if interaction:
                            opp.user_interaction = interaction.interaction_type  # 'like' or 'dislike'
                            if interaction.interaction_type == 'dislike':
                                opp.user_dislike_reason = interaction.dislike_reason
                        else:
                            opp.user_interaction = None
                    
                    logger.info(
                        f"👤 User Interactions | User: {user_id[:8]}... | "
                        f"Opportunities: {len(opportunity_ids)} | Duration: {interactions_time:.3f}s"
                    )
                except Exception as e:
                    logger.warning(f"Error fetching user interactions: {e}, continuing without interaction state")
            
            # Apply location filter if enabled and user_id is provided
            if config.LOCATION_FILTER_ENABLED and user_id:
                try:
                    location_filter_start = time.time()
                    user_profile = await self.users_profile_service.get_user_profile(user_id)
                    if user_profile and user_profile.city:
                        location_filter = LocationFilter()
                        user_location = f"{user_profile.city}"
                        if user_profile.country:
                            user_location += f", {user_profile.country}"
                        
                        original_count = len(opportunities_schema_list)
                        
                        # OPTIMIZATION: Geocode user location ONCE (not per opportunity)
                        user_location_normalized = location_filter._normalize_location(user_location.strip())
                        user_location_expanded = location_filter._expand_location_abbreviations(user_location_normalized)
                        user_coords_start = time.time()
                        user_coords = await location_filter._geocode(user_location_expanded)
                        user_coords_time = time.time() - user_coords_start
                        if user_coords_time > 0.1:
                            logger.debug(f"📍 User location geocoded in {user_coords_time:.3f}s")
                        
                        # OPTIMIZATION: Parallelize location filtering - check all opportunities concurrently
                        # Pass pre-geocoded user_coords to avoid redundant geocoding
                        reachability_tasks = [
                            location_filter.is_reachable(
                                user_location,
                                opp.location,
                                opp.opportunity_type,
                                user_coords=user_coords  # Reuse geocoded user location
                            )
                            for opp in opportunities_schema_list
                        ]
                        
                        reachability_results = await asyncio.gather(
                            *reachability_tasks,
                            return_exceptions=True
                        )
                        
                        # Filter opportunities based on parallel results
                        filtered_opportunities = [
                            opp for opp, is_reachable in zip(opportunities_schema_list, reachability_results)
                            if is_reachable and not isinstance(is_reachable, Exception)
                        ]
                        
                        opportunities_schema_list = filtered_opportunities
                        location_filter_time = time.time() - location_filter_start
                        logger.info(
                            f"📍 Location Filter | User location: {user_location} | "
                            f"Filtered: {original_count} -> {len(opportunities_schema_list)} | "
                            f"Duration: {location_filter_time:.3f}s"
                        )
                except UserProfileNotFoundError:
                    logger.debug(f"User profile not found for {user_id}, skipping location filter")
                except Exception as e:
                    logger.warning(f"Error applying location filter: {e}, continuing without filter", exc_info=True)
            
            # Convert and format currency amounts
            currency_start = time.time()
            opportunities_schema_list = await self._convert_and_format_opportunities(
                opportunities_schema_list, 
                preferred_currency
            )
            currency_time = time.time() - currency_start
            if currency_time > 0.1:  # Only log if it takes significant time
                logger.info(
                    f"💰 Currency Conversion | Target: {preferred_currency.upper()} | "
                    f"Opportunities: {len(opportunities_schema_list)} | Duration: {currency_time:.3f}s"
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
        user_id: Optional[str] = None,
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
            user_id: Optional user ID to fetch feedback patterns for ranking
            
        Returns:
            PageResponseSchema[OpportunitySchema]: Paginated opportunities matching user skills
        """
        logger.info(f"OpportunityService: Getting opportunities for user with skills: {user_skills}")
        logger.debug(
            f"Pagination - page: {pageable.page}, size: {pageable.size}, "
            f"deadline filter: {deadline}, expired: {expired}, type_category: {type_category}"
        )
        
        # Check if user is in cold start state
        if self.cold_start_service.is_cold_start_user(user_skills):
            logger.info(f"Cold start user detected (skills: {len(user_skills)}), returning trending opportunities")
            try:
                trending_opportunities = await self.cold_start_service.get_trending_opportunities(
                    limit=pageable.size or 25
                )
                
                # Convert and format opportunities
                trending_opportunities = await self._convert_and_format_opportunities(
                    trending_opportunities,
                    preferred_currency
                )
                
                # Paginate
                page = pageable.page or 1
                size = pageable.size or 25
                offset = (page - 1) * size
                paginated_opportunities = trending_opportunities[offset:offset + size]
                total_pages = math.ceil(len(trending_opportunities) / size) if trending_opportunities else 0
                
                logger.info(f"Returning {len(paginated_opportunities)} trending opportunities for cold start user")
                
                return PageResponseSchema[OpportunitySchema](
                    data=paginated_opportunities,
                    total_count=len(trending_opportunities),
                    page_size=size,
                    total_pages=total_pages
                )
            except Exception as e:
                logger.error(f"Error getting trending opportunities for cold start user: {e}", exc_info=True)
                # Fall through to normal flow if cold start fails
        
        if not user_skills:
            logger.warning("No user skills provided, returning empty result")
            return PageResponseSchema[OpportunitySchema](
                data=[],
                total_count=0,
                page_size=pageable.size,
                total_pages=0
            )
        
        try:
            ranking_limit = config.FOR_YOU_RANKING_LIMIT
            
            ranking_pageable = PageRequestSchema(
                page=1,
                size=ranking_limit,
                sort=pageable.sort,
                direction=pageable.direction
            )
            
            logger.debug(
                f"Fetching up to {ranking_limit} opportunities for ranking "
                f"(will paginate after ranking to page {pageable.page}, size {pageable.size})"
            )
            
            if deadline or expired or type_category:
                opportunities, total_count = await self.opportunity_repository.get_opportunities_by_skills_and_deadline(
                    user_skills,
                    ranking_pageable,
                    deadline,
                    expired,
                    type_category,
                )
            else:
                opportunities, total_count = await self.opportunity_repository.get_opportunities_by_skills(
                    user_skills,
                    ranking_pageable,
                    expired,
                    type_category,
                )
            
            ranked_total_count = min(total_count, ranking_limit)
            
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
                        know_more_link=get_custom_opportunity_link(opportunity_id=opportunity.id, title=opportunity.title, slug=opportunity.slug or ""),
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
            
            logger.info(
                f"OpportunityService: Found {len(opportunities_schema_list)} opportunities matching user skills "
                f"(total available: {total_count}, ranking limit: {ranking_limit})"
            )
            
            # Apply location filter if enabled and user_id is provided
            if config.LOCATION_FILTER_ENABLED and user_id:
                try:
                    location_filter_start = time.time()
                    user_profile = await self.users_profile_service.get_user_profile(user_id)
                    if user_profile and user_profile.city:
                        location_filter = LocationFilter()
                        user_location = f"{user_profile.city}"
                        if user_profile.country:
                            user_location += f", {user_profile.country}"
                        
                        original_count = len(opportunities_schema_list)
                        
                        # OPTIMIZATION: Geocode user location ONCE (not per opportunity)
                        user_location_normalized = location_filter._normalize_location(user_location.strip())
                        user_location_expanded = location_filter._expand_location_abbreviations(user_location_normalized)
                        user_coords_start = time.time()
                        user_coords = await location_filter._geocode(user_location_expanded)
                        user_coords_time = time.time() - user_coords_start
                        if user_coords_time > 0.1:
                            logger.debug(f"📍 User location geocoded in {user_coords_time:.3f}s")
                        
                        # OPTIMIZATION: Parallelize location filtering - check all opportunities concurrently
                        # Pass pre-geocoded user_coords to avoid redundant geocoding
                        reachability_tasks = [
                            location_filter.is_reachable(
                                user_location,
                                opp.location,
                                opp.opportunity_type,
                                user_coords=user_coords  # Reuse geocoded user location
                            )
                            for opp in opportunities_schema_list
                        ]
                        
                        reachability_results = await asyncio.gather(
                            *reachability_tasks,
                            return_exceptions=True
                        )
                        
                        # Filter opportunities based on parallel results
                        filtered_opportunities = [
                            opp for opp, is_reachable in zip(opportunities_schema_list, reachability_results)
                            if is_reachable and not isinstance(is_reachable, Exception)
                        ]
                        
                        opportunities_schema_list = filtered_opportunities
                        location_filter_time = time.time() - location_filter_start
                        logger.info(
                            f"📍 Location Filter | User location: {user_location} | "
                            f"Filtered: {original_count} -> {len(opportunities_schema_list)} | "
                            f"Duration: {location_filter_time:.3f}s"
                        )
                except UserProfileNotFoundError:
                    logger.debug(f"User profile not found for {user_id}, skipping location filter")
                except Exception as e:
                    logger.warning(f"Error applying location filter: {e}, continuing without filter", exc_info=True)
            
            user_feedback_patterns = None
            user_positive_feedback = None
            interactions = {}
            viewed_opportunity_similarity = None
            
            if user_id:
                opportunity_ids = [str(opp.id) for opp in opportunities_schema_list]
                
                try:
                    feedback_task = self._extract_user_feedback_patterns(user_id, opportunities_schema_list)
                    positive_feedback_task = self._extract_user_positive_feedback(user_id, opportunities_schema_list)
                    interactions_task = self.interaction_repository.get_user_interactions_for_opportunities(
                        user_id, opportunity_ids
                    )
                    viewed_similarity_task = self._extract_user_viewed_opportunities_similarity(
                        user_id, opportunities_schema_list
                    )
                    
                    user_feedback_patterns, user_positive_feedback, interactions, viewed_opportunity_similarity = await asyncio.gather(
                        feedback_task,
                        positive_feedback_task,
                        interactions_task,
                        viewed_similarity_task,
                        return_exceptions=True
                    )
                    
                    if isinstance(user_feedback_patterns, Exception):
                        logger.warning(f"Error extracting user feedback patterns: {user_feedback_patterns}, continuing without feedback")
                        user_feedback_patterns = None
                    elif user_feedback_patterns:
                        logger.info(
                            f"Extracted feedback patterns - types: {len(user_feedback_patterns.get('disliked_types', set()))}, "
                            f"platforms: {len(user_feedback_patterns.get('disliked_platforms', set()))}, "
                            f"reward_ranges: {len(user_feedback_patterns.get('disliked_reward_ranges', []))}, "
                            f"skills: {len(user_feedback_patterns.get('disliked_skills', set()))}"
                        )
                    
                    if isinstance(user_positive_feedback, Exception):
                        logger.warning(f"Error extracting positive feedback: {user_positive_feedback}, continuing without positive feedback")
                        user_positive_feedback = None
                    elif user_positive_feedback:
                        logger.info(f"Extracted positive feedback for {len(user_positive_feedback)} opportunities")
                    
                    if isinstance(interactions, Exception):
                        logger.warning(f"Error fetching user interactions: {interactions}, continuing without interaction state")
                        interactions = {}
                    else:
                        for opp in opportunities_schema_list:
                            interaction = interactions.get(str(opp.id))
                            if interaction:
                                opp.user_interaction = interaction.interaction_type  # 'like' or 'dislike'
                                if interaction.interaction_type == 'dislike':
                                    opp.user_dislike_reason = interaction.dislike_reason
                            else:
                                opp.user_interaction = None
                    
                    if isinstance(viewed_opportunity_similarity, Exception):
                        logger.warning(f"Error extracting viewed opportunities similarity: {viewed_opportunity_similarity}, continuing without view history")
                        viewed_opportunity_similarity = None
                    elif viewed_opportunity_similarity:
                        logger.info(f"Extracted view similarity scores for {len(viewed_opportunity_similarity)} opportunities")
                except Exception as e:
                    logger.warning(f"Error in parallel fetch operations: {e}, continuing without feedback/interactions")
            
            logger.info(
                f"Applying personalization ranking algorithm to {len(opportunities_schema_list)} opportunities"
            )
            opportunities_schema_list = self.ranker.rank_opportunities(
                opportunities_schema_list,
                user_skills,
                user_feedback_patterns,
                user_positive_feedback,
                viewed_opportunity_similarity
            )
            logger.info(f"Ranking complete - {len(opportunities_schema_list)} opportunities sorted by relevance")
            
            opportunities_schema_list = await self._convert_and_format_opportunities(
                opportunities_schema_list, 
                preferred_currency
            )
            
            page = pageable.page or 1
            size = pageable.size or 25
            offset = (page - 1) * size
            
            paginated_opportunities = opportunities_schema_list[offset:offset + size]
            total_pages = math.ceil(ranked_total_count / size) if ranked_total_count > 0 else 0
            
            logger.info(
                f"Paginated ranked results: page {page}, showing {len(paginated_opportunities)} of "
                f"{ranked_total_count} ranked opportunities (total available: {total_count})"
            )
            
            return PageResponseSchema[OpportunitySchema](
                data=paginated_opportunities,
                total_count=ranked_total_count,  # Use ranked count for pagination
                page_size=size,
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
        
        Optimized version that batches currency conversions by grouping opportunities
        by source currency and fetching exchange rates once per unique currency pair.
        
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
        
        conversion_start = time.time()
        logger.debug(f"Converting {len(opportunities)} opportunities to {target_currency.upper()}")
        
        # Group opportunities by source currency for batch processing
        opportunities_by_currency: Dict[str, List[OpportunitySchema]] = defaultdict(list)
        opportunities_without_reward = []
        
        for opp in opportunities:
            if opp.reward_amount and opp.currency:
                source_currency = opp.currency.lower().strip()
                opportunities_by_currency[source_currency].append(opp)
            else:
                opportunities_without_reward.append(opp)
                opp.formatted_reward_amount = None
        
        # Pre-fetch exchange rates for all unique source currencies in parallel
        # This ensures we only make one API call per unique currency (if cache miss)
        exchange_rate_tasks = {}
        for source_currency in opportunities_by_currency.keys():
            if source_currency != target_currency:
                exchange_rate_tasks[source_currency] = converter.get_exchange_rate(
                    source_currency, target_currency
                )
        
        # Fetch all exchange rates in parallel
        exchange_rates = {}
        if exchange_rate_tasks:
            try:
                rate_results = await asyncio.gather(*exchange_rate_tasks.values(), return_exceptions=True)
                for source_currency, rate_result in zip(exchange_rate_tasks.keys(), rate_results):
                    if isinstance(rate_result, Exception):
                        logger.warning(f"Failed to fetch exchange rate for {source_currency}: {rate_result}")
                        exchange_rates[source_currency] = None
                    else:
                        exchange_rates[source_currency] = rate_result
            except Exception as e:
                logger.warning(f"Error fetching exchange rates: {e}")
        
        # Convert and format all opportunities (now using cached/pre-fetched rates)
        conversion_tasks = []
        for source_currency, opps in opportunities_by_currency.items():
            if source_currency == target_currency:
                # Same currency - no conversion needed
                for opp in opps:
                    opp.formatted_reward_amount = formatter.format_amount(
                        opp.reward_amount, opp.currency
                    )
            else:
                rate = exchange_rates.get(source_currency)
                if rate is None:
                    # Fallback: try individual conversion
                    for opp in opps:
                        conversion_tasks.append(self._convert_single_opportunity(
                            opp, converter, formatter, target_currency
                        ))
                else:
                    # Batch convert using pre-fetched rate
                    for opp in opps:
                        try:
                            converted_amount = opp.reward_amount * rate
                            opp.formatted_reward_amount = formatter.format_with_conversion(
                                opp.reward_amount,
                                opp.currency,
                                converted_amount,
                                target_currency
                            )
                        except Exception as e:
                            logger.warning(f"Currency conversion failed for opportunity '{opp.title}': {e}")
                            opp.formatted_reward_amount = formatter.format_amount(
                                opp.reward_amount, opp.currency
                            )
        
        # Execute any fallback conversions in parallel
        if conversion_tasks:
            await asyncio.gather(*conversion_tasks, return_exceptions=True)
        
        conversion_time = time.time() - conversion_start
        unique_currencies = len(opportunities_by_currency)
        logger.debug(
            f"✅ Currency Conversion Complete | Opportunities: {len(opportunities)} | "
            f"Unique currencies: {unique_currencies} | Target: {target_currency.upper()} | "
            f"Duration: {conversion_time:.3f}s"
        )
        return opportunities
    
    async def _convert_single_opportunity(
        self,
        opp: OpportunitySchema,
        converter: CurrencyConverter,
        formatter: CurrencyFormatter,
        target_currency: str
    ) -> None:
        """Helper method to convert a single opportunity (fallback)."""
        try:
            converted_amount = await converter.convert(
                opp.reward_amount,
                opp.currency,
                target_currency
            )
            opp.formatted_reward_amount = formatter.format_with_conversion(
                opp.reward_amount,
                opp.currency,
                converted_amount,
                target_currency
            )
        except Exception as e:
            logger.warning(f"Currency conversion failed for opportunity '{opp.title}': {e}")
            opp.formatted_reward_amount = formatter.format_amount(
                opp.reward_amount, opp.currency
            )
    
    async def _extract_user_feedback_patterns(
        self,
        user_id: str,
        opportunities: List[OpportunitySchema]
    ) -> Optional[Dict[str, any]]:  # type: ignore
        """
        Extract user feedback patterns from dislike interactions.
        
        Args:
            user_id: User ID
            opportunities: List of opportunities to analyze (for fetching disliked opportunity details)
            
        Returns:
            Dict with feedback patterns:
            - disliked_types: set of opportunity types
            - disliked_platforms: set of platform names
            - disliked_reward_ranges: list of (min, max) tuples
            - disliked_skills: set of skills (from not_my_skillset feedback)
        """
        try:
            # Fetch all user dislikes
            dislike_interactions = await self.interaction_repository.get_user_dislikes(user_id)
            
            if not dislike_interactions:
                return None
            
            logger.debug(f"Found {len(dislike_interactions)} dislike interactions for user {user_id}")
            
            # Build sets for patterns
            disliked_types: Set[str] = set()
            disliked_platforms: Set[str] = set()
            disliked_reward_ranges: List[Tuple[float, float]] = []
            disliked_skills: Set[str] = set()
            
            # Get opportunity details for disliked opportunities
            opportunity_map = {str(opp.id): opp for opp in opportunities}
            
            for interaction in dislike_interactions:
                opp_id = interaction.opportunity_id
                reason = interaction.dislike_reason
                
                # Get opportunity details if available
                opp = opportunity_map.get(opp_id)
                if not opp:
                    # Try to fetch from repository if not in current list
                    try:
                        opp_orm = await self.opportunity_repository.get_by_id(int(opp_id))
                        if opp_orm:
                            opp = OpportunitySchema(
                                id=opp_orm.id,
                                title=opp_orm.title,
                                description=opp_orm.description,
                                platform_name=opp_orm.platform_name,
                                company_name=opp_orm.company_name,
                                company_logo=opp_orm.company_logo,
                                deadline=opp_orm.deadline,
                                key_skills=[skill.strip() for skill in opp_orm.key_skills.split(",")] if opp_orm.key_skills else [],
                                opportunity_type=opp_orm.opportunity_type,
                                location=opp_orm.location,
                                reward_amount=opp_orm.reward_amount,
                                currency=opp_orm.currency,
                                know_more_link=opp_orm.know_more_link,
                                platform_id=opp_orm.platform_id,
                                exclusive=opp_orm.exclusive,
                                active=opp_orm.active,
                                is_verified=opp_orm.is_verified,
                                is_featured=opp_orm.is_featured,
                                created_at=opp_orm.created_at,
                                updated_at=opp_orm.updated_at
                            )
                    except Exception as e:
                        logger.debug(f"Could not fetch opportunity {opp_id} for feedback pattern: {e}")
                        continue
                
                if not opp:
                    continue
                
                # Extract patterns based on reason
                if reason == 'not_my_skillset':
                    # Add skills to disliked_skills set
                    for skill in opp.key_skills:
                        disliked_skills.add(skill.lower().strip())
                
                elif reason == 'too_low_reward':
                    # Add reward range (create a range around the disliked reward)
                    if opp.reward_amount:
                        # Create range: [0, reward_amount * 1.2] to catch similar low rewards
                        disliked_reward_ranges.append((0.0, opp.reward_amount * 1.2))
                
                elif reason == 'wrong_location':
                    # Location is less useful for ranking, skip for now
                    pass
                
                elif reason in ['spam_irrelevant', 'already_knew_this']:
                    # These are opportunity-specific, not pattern-based
                    pass
                
                # Always track type and platform (hard negatives)
                disliked_types.add(opp.opportunity_type)
                disliked_platforms.add(opp.platform_name)
            
            # Merge overlapping reward ranges
            if disliked_reward_ranges:
                disliked_reward_ranges = self._merge_reward_ranges(disliked_reward_ranges)
            
            patterns = {
                'disliked_types': disliked_types,
                'disliked_platforms': disliked_platforms,
                'disliked_reward_ranges': disliked_reward_ranges,
                'disliked_skills': disliked_skills
            }
            
            return patterns if any(patterns.values()) else None
            
        except Exception as e:
            logger.error(f"Error extracting feedback patterns for user {user_id}: {e}", exc_info=True)
            return None
    
    async def _extract_user_positive_feedback(
        self,
        user_id: str,
        opportunities: List[OpportunitySchema]
    ) -> Optional[Dict[str, float]]:
        """
        Extract user positive feedback and calculate similarity scores.
        
        Args:
            user_id: User ID
            opportunities: List of opportunities to score
            
        Returns:
            Dict mapping opportunity_id -> similarity_score (0.0-1.0)
            Higher scores indicate more similarity to liked opportunities
        """
        try:
            # Fetch all user likes
            like_interactions = await self.interaction_repository.get_user_likes(user_id)
            
            if not like_interactions:
                return None
            
            logger.debug(f"Found {len(like_interactions)} like interactions for user {user_id}")
            
            # Fetch liked opportunities
            liked_opportunity_ids = [interaction.opportunity_id for interaction in like_interactions]
            liked_opportunities = []
            
            for opp_id in liked_opportunity_ids:
                try:
                    opp_orm = await self.opportunity_repository.get_by_id(int(opp_id))
                    if opp_orm:
                        opp = OpportunitySchema(
                            id=opp_orm.id,
                            title=opp_orm.title,
                            description=opp_orm.description,
                            platform_name=opp_orm.platform_name,
                            company_name=opp_orm.company_name,
                            company_logo=opp_orm.company_logo,
                            deadline=opp_orm.deadline,
                            key_skills=[skill.strip() for skill in opp_orm.key_skills.split(",")] if opp_orm.key_skills else [],
                            opportunity_type=opp_orm.opportunity_type,
                            location=opp_orm.location,
                            reward_amount=opp_orm.reward_amount,
                            currency=opp_orm.currency,
                            know_more_link=opp_orm.know_more_link,
                            platform_id=opp_orm.platform_id,
                            exclusive=opp_orm.exclusive,
                            active=opp_orm.active,
                            is_verified=opp_orm.is_verified,
                            is_featured=opp_orm.is_featured,
                            created_at=opp_orm.created_at,
                            updated_at=opp_orm.updated_at
                        )
                        liked_opportunities.append(opp)
                except Exception as e:
                    logger.debug(f"Could not fetch liked opportunity {opp_id}: {e}")
                    continue
            
            if not liked_opportunities:
                return None
            
            # Calculate similarity scores for each opportunity
            similarity_scores: Dict[str, float] = {}
            
            for opp in opportunities:
                opp_id = str(opp.id)
                max_similarity = 0.0
                
                # Compare with each liked opportunity
                for liked_opp in liked_opportunities:
                    similarity = self._calculate_opportunity_similarity(opp, liked_opp)
                    max_similarity = max(max_similarity, similarity)
                
                # Average similarity across all liked opportunities
                if max_similarity > 0:
                    similarity_scores[opp_id] = max_similarity
            
            return similarity_scores if similarity_scores else None
            
        except Exception as e:
            logger.error(f"Error extracting positive feedback for user {user_id}: {e}", exc_info=True)
            return None
    
    async def _extract_user_viewed_opportunities_similarity(
        self,
        user_id: str,
        opportunities: List[OpportunitySchema]
    ) -> Optional[Dict[str, float]]:
        """
        Extract user viewed opportunities and calculate similarity scores.
        
        Args:
            user_id: User ID
            opportunities: List of opportunities to score
            
        Returns:
            Dict mapping opportunity_id -> similarity_score (0.0-1.0)
            Higher scores indicate more similarity to viewed opportunities
        """
        try:
            # Fetch all viewed opportunity IDs
            viewed_opportunity_ids = await self.interaction_repository.get_user_viewed_opportunities(user_id)
            
            if not viewed_opportunity_ids:
                return None
            
            logger.debug(f"Found {len(viewed_opportunity_ids)} viewed opportunities for user {user_id}")
            
            # Fetch viewed opportunities
            viewed_opportunities = []
            
            for opp_id in viewed_opportunity_ids:
                try:
                    opp_orm = await self.opportunity_repository.get_by_id(int(opp_id))
                    if opp_orm:
                        opp = OpportunitySchema(
                            id=opp_orm.id,
                            title=opp_orm.title,
                            description=opp_orm.description,
                            platform_name=opp_orm.platform_name,
                            company_name=opp_orm.company_name,
                            company_logo=opp_orm.company_logo,
                            deadline=opp_orm.deadline,
                            key_skills=[skill.strip() for skill in opp_orm.key_skills.split(",")] if opp_orm.key_skills else [],
                            opportunity_type=opp_orm.opportunity_type,
                            location=opp_orm.location,
                            reward_amount=opp_orm.reward_amount,
                            currency=opp_orm.currency,
                            know_more_link=opp_orm.know_more_link,
                            platform_id=opp_orm.platform_id,
                            exclusive=opp_orm.exclusive,
                            active=opp_orm.active,
                            is_verified=opp_orm.is_verified,
                            is_featured=opp_orm.is_featured,
                            created_at=opp_orm.created_at,
                            updated_at=opp_orm.updated_at
                        )
                        viewed_opportunities.append(opp)
                except Exception as e:
                    logger.debug(f"Could not fetch viewed opportunity {opp_id}: {e}")
                    continue
            
            if not viewed_opportunities:
                return None
            
            # Calculate similarity scores for each opportunity
            similarity_scores: Dict[str, float] = {}
            
            for opp in opportunities:
                opp_id = str(opp.id)
                max_similarity = 0.0
                
                # Compare with each viewed opportunity
                for viewed_opp in viewed_opportunities:
                    similarity = self._calculate_opportunity_similarity(opp, viewed_opp)
                    max_similarity = max(max_similarity, similarity)
                
                # Store max similarity across all viewed opportunities
                if max_similarity > 0:
                    similarity_scores[opp_id] = max_similarity
            
            return similarity_scores if similarity_scores else None
            
        except Exception as e:
            logger.error(f"Error extracting viewed opportunities similarity for user {user_id}: {e}", exc_info=True)
            return None
    
    def _calculate_opportunity_similarity(
        self,
        opp1: OpportunitySchema,
        opp2: OpportunitySchema
    ) -> float:
        """
        Calculate similarity score between two opportunities (0.0-1.0).
        
        Factors:
        - Skill overlap (40%)
        - Same opportunity type (30%)
        - Same platform (20%)
        - Similar reward range (10%)
        """
        score = 0.0
        
        # Skill overlap (40%)
        skills1 = set(skill.lower().strip() for skill in (opp1.key_skills or []))
        skills2 = set(skill.lower().strip() for skill in (opp2.key_skills or []))
        
        if skills1 and skills2:
            intersection = len(skills1 & skills2)
            union = len(skills1 | skills2)
            skill_similarity = intersection / union if union > 0 else 0.0
            score += 0.4 * skill_similarity
        
        # Same opportunity type (30%)
        if opp1.opportunity_type == opp2.opportunity_type:
            score += 0.3
        
        # Same platform (20%)
        if opp1.platform_name == opp2.platform_name:
            score += 0.2
        
        # Similar reward range (10%)
        if opp1.reward_amount and opp2.reward_amount:
            # Check if rewards are in similar range (within 50% of each other)
            reward_diff = abs(opp1.reward_amount - opp2.reward_amount)
            avg_reward = (opp1.reward_amount + opp2.reward_amount) / 2
            if avg_reward > 0:
                reward_similarity = 1.0 - min(1.0, reward_diff / avg_reward)
                score += 0.1 * reward_similarity
        
        return min(1.0, score)
    
    def _merge_reward_ranges(self, ranges: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """
        Merge overlapping reward ranges.
        
        Args:
            ranges: List of (min, max) tuples
            
        Returns:
            Merged list of non-overlapping ranges
        """
        if not ranges:
            return []
        
        # Sort by min value
        sorted_ranges = sorted(ranges, key=lambda x: x[0])
        merged = [sorted_ranges[0]]
        
        for current_min, current_max in sorted_ranges[1:]:
            last_min, last_max = merged[-1]
            
            # If ranges overlap or are adjacent, merge them
            if current_min <= last_max:
                merged[-1] = (last_min, max(last_max, current_max))
            else:
                merged.append((current_min, current_max))
        
        return merged