"""
Recompute For You Service.

Background service for recomputing personalized opportunity rankings.
"""

import asyncio
import logging
import math
import time
from collections import defaultdict
from typing import Optional, List, Dict, Set, cast

from app.repository.opportunity import OpportunityRepository
from app.repository.users_profile import UsersProfileRepository, UserProfileNotFoundError
from app.repository.user_opportunity_interaction import UserOpportunityInteractionRepository
from app.service.opportunity.ranker import OpportunityRanker, FeedbackPatterns
from app.service.cache.for_you import ForYouCacheService
from shared.models.opportunity import OpportunityOrm
from shared.schemas.opportunity import OpportunitySchema
from shared.utils.currency import CurrencyFormatter
from infra.currency.converter import CurrencyConverter
import datetime

logger = logging.getLogger(__name__)


# Maximum opportunities to consider for ranking
FOR_YOU_RANKING_LIMIT = 200

# Minimum skills required for personalization (cold start threshold)
COLD_START_THRESHOLD = 3


class RecomputeForYouService:
    """
    Background service for recomputing personalized opportunities.
    
    This service:
    1. Fetches user profile (skills, preferences)
    2. Gets opportunities matching user skills
    3. Extracts feedback patterns from user history
    4. Applies personalized ranking algorithm
    5. Caches the result in Redis
    
    Called when:
    - User updates their profile
    - User reaches feedback threshold
    - Cache expires
    - Manual trigger
    """
    
    def __init__(self):
        self.opportunity_repo = OpportunityRepository()
        self.profile_repo = UsersProfileRepository()
        self.interaction_repo = UserOpportunityInteractionRepository()
        self.ranker = OpportunityRanker()
        self.cache_service = ForYouCacheService()
        self.converter = CurrencyConverter()
        self.formatter = CurrencyFormatter()
    
    async def recompute_for_user(
        self,
        user_id: str,
        reason: str = "manual",
        page: int = 1,
        page_size: int = 25
    ) -> None:
        """
        Recompute and cache personalized opportunities for a user.
        
        Args:
            user_id: User identifier
            reason: Reason for recompute (for logging)
            page: Page number (for pagination)
            page_size: Results per page
        """
        logger.info(f"Starting recompute for user {user_id} (reason: {reason})")
        
        try:
            # 1. Fetch user profile
            profile = await self.profile_repo.get_by_user_id(user_id)
            
            if not profile:
                logger.warning(f"Profile not found for user {user_id}, skipping recompute")
                return
            
            user_skills = profile.key_skills or []
            preferred_currency = (profile.preferred_currency or "USD").upper()
            
            # 2. Handle cold start users
            if len(cast(List[str], user_skills)) < COLD_START_THRESHOLD:
                logger.info(f"Cold start user {user_id} ({len(cast(List[str], user_skills))} skills), using trending")
                opportunities = await self.opportunity_repo.get_trending_opportunities(
                    limit=page_size
                )
                await self._cache_result(user_id, opportunities, 0, preferred_currency, page_size)
                return
            
            # 3. Fetch matching opportunities
            opportunities = await self.opportunity_repo.get_opportunities_by_skills(
                user_skills=cast(List[str], user_skills),
                limit=FOR_YOU_RANKING_LIMIT
            )
            
            if not opportunities:
                logger.info(f"No matching opportunities for user {user_id}")
                await self._cache_result(user_id, [], 0, preferred_currency, page_size)
                return
            
            # 4. Fetch user feedback history in parallel
            likes_task = self.interaction_repo.get_user_likes(user_id)
            dislikes_task = self.interaction_repo.get_user_dislikes(user_id)
            views_task = self.interaction_repo.get_user_views(user_id)
            
            liked_ids, dislikes, viewed_ids = await asyncio.gather(
                likes_task, dislikes_task, views_task
            )
            
            liked_set = set(liked_ids)
            viewed_set = set(viewed_ids)
            
            # 5. Extract feedback patterns from dislikes
            feedback_patterns = None
            if dislikes:
                # Build opportunity lookup for pattern extraction
                opp_lookup = {str(o.id): o for o in opportunities}
                feedback_patterns = OpportunityRanker.extract_feedback_patterns(
                    dislikes, opp_lookup
                )
                logger.debug(
                    f"Extracted feedback patterns: "
                    f"types={len(feedback_patterns.disliked_types)}, "
                    f"platforms={len(feedback_patterns.disliked_platforms)}"
                )
            
            # 6. Apply ranking algorithm
            ranked = self.ranker.rank_opportunities(
                opportunities=opportunities,
                user_skills=cast(List[str], user_skills),
                liked_opportunity_ids=liked_set,
                viewed_opportunity_ids=viewed_set,
                feedback_patterns=feedback_patterns
            )
            
            # 7. Paginate results
            total = len(ranked)
            start = (page - 1) * page_size
            end = start + page_size
            paginated = ranked[start:end]
            
            # 8. Cache result
            await self._cache_result(user_id, paginated, total, preferred_currency, page_size)
            
            logger.info(
                f"Recompute complete for user {user_id}: "
                f"{len(paginated)}/{total} opportunities cached"
            )
            
        except Exception as e:
            logger.error(f"Recompute failed for user {user_id}: {e}", exc_info=True)
            # Don't re-raise - this is background processing
    
    async def _cache_result(
        self,
        user_id: str,
        opportunities: List[OpportunityOrm],
        total_count: int,
        preferred_currency: str,
        page_size: int = 25
    ) -> None:
        """
        Cache the recomputed result.
        
        Args:
            user_id: User identifier
            opportunities: Ranked opportunities
            total_count: Total count before pagination
            preferred_currency: User's preferred currency
            page_size: Page size for pagination
        """
        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0
        
        # Convert to schema for formatting
        opportunity_schemas = [OpportunitySchema.from_orm_entity(o) for o in opportunities]
        
        # Batch convert and format currency
        formatted_schemas = await self._convert_and_format_opportunities(
            opportunity_schemas, 
            preferred_currency
        )
        
        # Convert back to serializable format (maintaining compatibility with existing cache format)
        result = {
            "data": [self._schema_to_dict(s) for s in formatted_schemas],
            "total_count": total_count,
            "total_pages": total_pages,
            "page_size": page_size,
            "cached_at": self._now_iso()
        }
        
        await self.cache_service.set_cached(user_id, result)

    def _schema_to_dict(self, schema: OpportunitySchema) -> dict:
        """Convert OpportunitySchema to serializable dict for cache."""
        # Use model_dump to get all fields including the ones manually set like formatted_reward_amount
        return schema.model_dump(mode='json')

    async def _convert_and_format_opportunities(
        self,
        opportunities: List[OpportunitySchema],
        target_currency: str
    ) -> List[OpportunitySchema]:
        """
        Convert reward amounts to target currency and format display string.
        
        Args:
            opportunities: List of opportunity schemas
            target_currency: User's preferred currency
        """
        if not opportunities:
            return opportunities
        
        target_currency = target_currency.lower().strip()
        
        # Group opportunities by source currency
        opps_by_currency: Dict[str, List[OpportunitySchema]] = defaultdict(list)
        for opp in opportunities:
            if opp.reward_amount and opp.currency:
                opps_by_currency[opp.currency.lower().strip()].append(opp)
            else:
                opp.formatted_reward_amount = None
        
        # Fetch exchange rates
        exchange_rate_tasks = {}
        for source_currency in opps_by_currency.keys():
            if source_currency != target_currency:
                exchange_rate_tasks[source_currency] = self.converter.get_exchange_rate(
                    source_currency, target_currency
                )
        
        exchange_rates = {}
        if exchange_rate_tasks:
            rate_results = await asyncio.gather(*exchange_rate_tasks.values(), return_exceptions=True)
            for source_currency, rate in zip(exchange_rate_tasks.keys(), rate_results):
                exchange_rates[source_currency] = rate if not isinstance(rate, Exception) else None
        
        # Apply conversion and formatting
        for source_currency, opps in opps_by_currency.items():
            if source_currency == target_currency:
                for opp in opps:
                    opp.formatted_reward_amount = self.formatter.format_amount(
                        cast(float, opp.reward_amount), cast(str, opp.currency)
                    )
            else:
                rate = exchange_rates.get(source_currency)
                if rate is None:
                    # Fallback to individual
                    for opp in opps:
                        await self._convert_single_opportunity(opp, target_currency)
                else:
                    for opp in opps:
                        converted = cast(float, opp.reward_amount) * rate
                        opp.formatted_reward_amount = self.formatter.format_with_conversion(
                            cast(float, opp.reward_amount), cast(str, opp.currency), converted, target_currency
                        )
        
        return opportunities

    async def _convert_single_opportunity(self, opp: OpportunitySchema, target_currency: str) -> None:
        """Helper for fallback conversion."""
        try:
            converted = await self.converter.convert(
                cast(float, opp.reward_amount), cast(str, opp.currency), target_currency
            )
            opp.formatted_reward_amount = self.formatter.format_with_conversion(
                cast(float, opp.reward_amount), cast(str, opp.currency), converted, target_currency
            )
        except Exception:
            opp.formatted_reward_amount = self.formatter.format_amount(
                cast(float, opp.reward_amount), cast(str, opp.currency)
            )

    def _now_iso(self) -> str:
        """Get current time as ISO string."""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc).isoformat()
    
    async def batch_recompute(
        self,
        user_ids: List[str],
        concurrency: int = 10
    ) -> Dict[str, bool]:
        """
        Batch recompute for multiple users.
        
        Args:
            user_ids: List of user IDs
            concurrency: Max concurrent recomputes
            
        Returns:
            Dict of user_id -> success status
        """
        results = {}
        semaphore = asyncio.Semaphore(concurrency)
        
        async def recompute_one(uid: str) -> tuple:
            async with semaphore:
                try:
                    await self.recompute_for_user(uid, reason="batch")
                    return (uid, True)
                except Exception as e:
                    logger.error(f"Batch recompute failed for {uid}: {e}")
                    return (uid, False)
        
        tasks = [recompute_one(uid) for uid in user_ids]
        completed = await asyncio.gather(*tasks)
        
        for uid, success in completed:
            results[uid] = success
        
        return results
