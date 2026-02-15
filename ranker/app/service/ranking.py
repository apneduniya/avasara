"""
Ranking service - computes and persists user opportunity rankings.
"""

import logging
from typing import List, Dict, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from shared.models.core.pageable import PageRequestSchema

from app.service.ranker import OpportunityRanker
from app.service.matcher import OpportunityMatcher
from app.service.location_matcher import RankerLocationMatcher
from app.repository.ranking import RankingRepository
from app.repository.opportunity import OpportunityRepository
from app.repository.users_profile import UsersProfileRepository
from app.repository.interaction import InteractionRepository
from app.service.trending.service import TrendingService
from infra.config import config

logger = logging.getLogger(__name__)


class RankingService:
    """Service for computing and persisting user opportunity rankings."""
    
    def __init__(self):
        self.ranker = OpportunityRanker()
        self.matcher = OpportunityMatcher()
        self.ranking_repo = RankingRepository()
        self.opportunity_repo = OpportunityRepository()
        self.users_repo = UsersProfileRepository()
        self.interaction_repo = InteractionRepository()
        self.trending_service = TrendingService()
    
    async def compute_and_persist_user_ranking(
        self,
        user_id: str,
        reason: str,
        session: AsyncSession | None = None
    ) -> bool:
        """
        Compute complete ranking for a user and persist to database.
        Includes cold start and fallback logic.
        
        Args:
            user_id: User to compute ranking for
            reason: Reason for recomputation (scrape, feedback, profile_change)
            session: Optional database session
            
        Returns:
            True if ranking was computed and saved
        """
        try:
            logger.info(f"Computing ranking for user {user_id}, reason: {reason}")
            
            # Load user profile
            user_profile = await self.users_repo.get_by_user_id(user_id, session=session)
            if not user_profile:
                logger.warning(f"User {user_id} not found, skipping ranking")
                return False
            
            user_skills = user_profile.key_skills or []
            user_tech_skills = user_profile.technical_skills or []
            ranked_tuples: List[tuple[int, float]] = []
            
            # Fetch disliked opportunities to exclude them
            disliked_ids = await self.interaction_repo.get_disliked_opportunity_ids(user_id)
            
            # Handle cold start users (no skills)
            if not user_skills or len(user_skills) == 0:
                logger.info(f"Cold start user {user_id}, using trending opportunities")
                trending_opportunities = await self.trending_service.get_trending_opportunities(limit=config.RANKING_RECENT_OPPORTUNITIES_LIMIT, session=session)
                # Filter out disliked and archived
                ranked_tuples = [
                    (opp.id, 0.5) for opp in trending_opportunities 
                    if opp.id is not None and opp.id not in disliked_ids and not getattr(opp, 'is_archived', False)
                ]
            else:
                # Get matching opportunities
                matched_opportunities = await self.matcher.get_opportunities_for_user_skills(
                    user_skills,
                    limit=config.FOR_YOU_RANKING_LIMIT,  # Get large pool for ranking
                    session=session
                )
                
                # Filter out disliked and archived opportunities
                matched_opportunities = [
                    opp for opp in matched_opportunities 
                    if opp.id is not None and opp.id not in disliked_ids and not getattr(opp, 'is_archived', False)
                ]

                if not matched_opportunities:
                    logger.info(f"No opportunities found for user {user_id}, using fallback")
                    # Use multi-layered fallback
                    fallback_opportunities = await self._get_fallback_opportunities(
                        user_skills, limit=config.RANKING_RECENT_OPPORTUNITIES_LIMIT, session=session
                    )
                    # Filter out disliked and archived
                    fallback_opportunities = [
                        opp for opp in fallback_opportunities 
                        if opp.id is not None and opp.id not in disliked_ids and not getattr(opp, 'is_archived', False)
                    ]
                    # Apply location filtering to fallback opportunities
                    filtered_fallback = await self._filter_opportunities_by_location(
                        fallback_opportunities, user_profile
                    )
                    ranked_tuples = [(opp.id, 0.3) for opp in filtered_fallback if opp.id is not None]  # Lower scores for fallback
                else:
                    # Apply location filtering before ranking
                    filtered_opportunities = await self._filter_opportunities_by_location(
                        matched_opportunities, user_profile
                    )

                    if not filtered_opportunities:
                        logger.info(f"No location-matched opportunities found for user {user_id}, using fallback")
                        # Use multi-layered fallback
                        fallback_opportunities = await self._get_fallback_opportunities(
                            user_skills, limit=config.RANKING_RECENT_OPPORTUNITIES_LIMIT, session=session
                        )
                        # Filter out disliked and archived
                        fallback_opportunities = [
                            opp for opp in fallback_opportunities 
                            if opp.id is not None and opp.id not in disliked_ids and not getattr(opp, 'is_archived', False)
                        ]
                        filtered_fallback = await self._filter_opportunities_by_location(
                            fallback_opportunities, user_profile
                        )
                        ranked_tuples = [(opp.id, 0.3) for opp in filtered_fallback if opp.id is not None]  # Lower scores for fallback
                    else:
                        # Rank opportunities using algorithm
                        ranked_opportunities = self.ranker.rank_opportunities(
                            opportunities=filtered_opportunities,
                            user_key_skills=user_skills,
                            user_tech_skills=user_tech_skills
                        )

                        # Convert to (opportunity_id, score) tuples
                        ranked_tuples = [(opp.id, getattr(opp, '_relevance_score', 0.0)) for opp in ranked_opportunities[:config.RANKING_RECENT_OPPORTUNITIES_LIMIT] if opp.id is not None]  # Limit to configured limit
            
            # Persist ranking
            await self.ranking_repo.save_user_ranking(
                user_id=user_id,
                ranked_opportunities=ranked_tuples,
                reason=reason,
                session=session
            )
            
            logger.info(f"Saved ranking for user {user_id}: {len(ranked_tuples)} opportunities")
            return True
            
        except Exception as e:
            logger.error(f"Error computing ranking for user {user_id}: {e}", exc_info=True)
            raise
    
    async def _get_fallback_opportunities(
        self,
        user_skills: List[str],
        limit: int = config.RANKING_RECENT_OPPORTUNITIES_LIMIT,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """Get fallback opportunities using multi-layered strategy."""
        try:
            opportunities = []
            
            # Strategy 1: Skill-filtered recent opportunities
            if user_skills:
                skill_filtered = await self._get_skill_filtered_recent(
                    user_skills, limit, session
                )
                opportunities.extend(skill_filtered)
            
            # Strategy 2: Popular opportunities (if we need more)
            if len(opportunities) < limit:
                remaining = limit - len(opportunities)
                popular = await self._get_popular_opportunities(remaining, session)
                # Deduplicate
                existing_ids = {opp.id for opp in opportunities}
                new_popular = [opp for opp in popular if opp.id not in existing_ids]
                opportunities.extend(new_popular)
            
            # Strategy 3: Trending opportunities (if we still need more)
            if len(opportunities) < limit:
                remaining = limit - len(opportunities)
                trending = await self.trending_service.get_trending_opportunities(limit=remaining, session=session)
                # Deduplicate
                existing_ids = {opp.id for opp in opportunities}
                new_trending = [opp for opp in trending if opp.id not in existing_ids]
                opportunities.extend(new_trending)
            
            return opportunities[:limit]
            
        except Exception as e:
            logger.error(f"Error getting fallback opportunities: {e}")
            return []
    
    async def _get_skill_filtered_recent(
        self,
        user_skills: List[str],
        limit: int,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """Get recent opportunities filtered by user skills."""
        try:
            pageable = PageRequestSchema(page=1, size=limit, sort="created_at", direction="DESC")
            
            opportunities, _ = await self.opportunity_repo.get_opportunities_by_skills(
                user_skills, pageable, expired=False, session=session
            )
            
            # Convert to schemas
            opportunity_schemas = []
            for opp in opportunities:
                try:
                    schema = OpportunitySchema.from_orm_entity(opp)
                    opportunity_schemas.append(schema)
                except Exception as e:
                    logger.warning(f"Error converting opportunity {opp.id} to schema: {e}")
                    continue
            
            return opportunity_schemas
            
        except Exception as e:
            logger.error(f"Error getting skill-filtered opportunities: {e}")
            return []
    
    async def _get_popular_opportunities(
        self,
        limit: int,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """Get popular opportunities based on interaction counts."""
        try:
            pageable = PageRequestSchema(page=1, size=limit, sort="interaction_count", direction="DESC")

            opportunities, _ = await self.opportunity_repo.get_opportunities(
                pageable, expired=False, session=session
            )

            # Convert to schemas
            opportunity_schemas = []
            for opp in opportunities:
                try:
                    schema = OpportunitySchema.from_orm_entity(opp)
                    opportunity_schemas.append(schema)
                except Exception as e:
                    logger.warning(f"Error converting opportunity {opp.id} to schema: {e}")
                    continue

            return opportunity_schemas

        except Exception as e:
            logger.error(f"Error getting popular opportunities: {e}")
            return []

    async def _filter_opportunities_by_location(
        self,
        opportunities: List[OpportunitySchema],
        user_profile: UserProfileSchema
    ) -> List[OpportunitySchema]:
        """Filter opportunities by user location, discarding those that don't match."""
        if not opportunities:
            return opportunities

        # If user has no location, only allow remote opportunities
        user_city = user_profile.current_city or user_profile.city or ""
        user_country = user_profile.current_country or user_profile.country or ""
        
        if not user_city and not user_country:
            return [opp for opp in opportunities if (opp.location or "").lower().strip() == "remote"]
            
        filtered_opportunities = []
        for opp in opportunities:
            try:
                # Check current location
                is_match = await RankerLocationMatcher.is_location_match(
                    user_city=user_profile.current_city or "",
                    user_country=user_profile.current_country or "",
                    opp_location=opp.location or "",
                    opp_type=opp.opportunity_type or "",
                    is_big=opp.is_big or False
                )
                
                if not is_match:
                    # Try base location as fallback
                    is_match = await RankerLocationMatcher.is_location_match(
                        user_city=user_profile.city or "",
                        user_country=user_profile.country or "",
                        opp_location=opp.location or "",
                        opp_type=opp.opportunity_type or "",
                        is_big=opp.is_big or False
                    )

                if is_match:
                    filtered_opportunities.append(opp)
            except Exception as e:
                logger.warning(f"Error checking location match for opportunity {opp.id}: {e}")
                # On error, discard the opportunity to be safe
                continue

        logger.info(f"Location filtering: {len(opportunities)} -> {len(filtered_opportunities)} opportunities")
        return filtered_opportunities
    
    async def compute_ranking_for_opportunity(
        self,
        opportunity_id: int,
        platform_name: str,
        session: AsyncSession | None = None
    ) -> int:
        """
        Compute rankings for all users who match a new opportunity.
        
        Args:
            opportunity_id: New opportunity to rank for users
            platform_name: Platform where opportunity was found
            session: Optional database session
            
        Returns:
            Number of users whose rankings were updated
        """
        try:
            logger.info(f"Computing rankings for opportunity {opportunity_id} from {platform_name}")
            
            # Load opportunity and convert to schema
            orm_opportunity = await self.opportunity_repo.get_by_id(opportunity_id, session=session)
            if not orm_opportunity:
                logger.error(f"Opportunity {opportunity_id} not found")
                return 0
            
            opportunity = OpportunitySchema.from_orm_entity(orm_opportunity)
            
            # Find users who match this opportunity
            matched_users = await self.matcher.match_opportunity_with_users_and_skills(
                opportunity,
                min_skill_overlap=1,
                rank_by_relevance=False,  # We'll do our own ranking
                session=session
            )
            
            if not matched_users:
                logger.info(f"No users matched opportunity {opportunity_id}")
                return 0
            
            # Recompute ranking for each matched user
            updated_count = 0
            for user, _, _ in matched_users:
                try:
                    success = await self.compute_and_persist_user_ranking(
                        user_id=user.user_id,
                        reason=f"new_opportunity_{platform_name}",
                        session=session
                    )
                    if success:
                        updated_count += 1
                except Exception as e:
                    logger.error(f"Error updating ranking for user {user.user_id}: {e}")
                    continue
            
            logger.info(f"Updated rankings for {updated_count} users due to opportunity {opportunity_id}")
            return updated_count
            
        except Exception as e:
            logger.error(f"Error computing rankings for opportunity {opportunity_id}: {e}", exc_info=True)
            raise
