"""
Opportunity matcher service for the ranker.

Matches opportunities to users based on skills.
"""

import logging
from typing import List, Dict, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from shared.models.core.pageable import PageRequestSchema

from app.repository.users_profile import UsersProfileRepository
from app.repository.opportunity import OpportunityRepository

from app.service.location_matcher import RankerLocationMatcher

logger = logging.getLogger(__name__)


class OpportunityMatcher:
    """Service for matching opportunities with capable users."""
    
    def __init__(self):
        self.users_repo = UsersProfileRepository()
        self.opportunity_repo = OpportunityRepository()
        logger.info("Initialized OpportunityMatcher")
    
    async def get_opportunities_for_user_skills(
        self,
        user_skills: List[str],
        limit: int = 1000,
        session: AsyncSession | None = None
    ) -> List[OpportunitySchema]:
        """Get opportunities that match user skills.
        
        Args:
            user_skills: List of user skills
            limit: Maximum number of opportunities to return
            session: Optional database session
            
        Returns:
            List of matching opportunities
        """
        if not user_skills:
            return []
        
        # Normalize skills
        normalized_skills = [s.lower().strip() for s in user_skills if s]
        
        # Get opportunities for each skill and deduplicate
        opportunity_map: Dict[int, OpportunitySchema] = {}
        
        for skill in normalized_skills:
            try:
                opportunities, _ = await self.opportunity_repo.get_opportunities_by_skills(
                    skills=[skill], pageable=PageRequestSchema(page=1, size=limit, sort="created_at", direction="DESC"), session=session
                )
                for opp in opportunities:
                    if opp.id not in opportunity_map:
                        opportunity_map[opp.id] = opp
            except Exception as e:
                logger.error(f"Error fetching opportunities for skill '{skill}': {e}")
                continue
        
        return list(opportunity_map.values())[:limit]
    
    async def match_opportunity_with_users_and_skills(
        self,
        opportunity: OpportunitySchema,
        min_skill_overlap: int = 1,
        rank_by_relevance: bool = True,
        session: AsyncSession | None = None
    ) -> List[Tuple[UserProfileSchema, List[str], float]]:
        """Match an opportunity with capable users and return matched skills with scores.

        Args:
            opportunity: The opportunity to match
            min_skill_overlap: Minimum number of matching skills required
            rank_by_relevance: If True, rank users by match score
            session: Optional database session

        Returns:
            List of tuples (user, matched_skills, match_score), ranked by relevance
        """
        logger.info(
            f"Matching opportunity '{opportunity.title}' | "
            f"Required skills: {opportunity.key_skills}"
        )

        if not opportunity.key_skills:
            logger.warning(f"No key skills for opportunity '{opportunity.title}'")
            return []

        # Normalize opportunity skills - handle both list and string (if ORM passed)
        opp_skills = opportunity.key_skills
        if isinstance(opp_skills, str):
            opp_skills = [s.strip() for s in opp_skills.split(",") if s.strip()]
        
        normalized_opp_skills = [s.lower().strip() for s in (opp_skills or []) if s]

        # Get all users that match any of the skills (batch query)
        try:
            potential_users = await self.users_repo.get_users_matching_any_skills(
                normalized_opp_skills, session=session
            )
            logger.debug(f"Found {len(potential_users)} potential users matching any skill")
        except Exception as e:
            logger.error(f"Error fetching potential users: {e}")
            return []

        # Calculate match scores and filter
        user_match_data: List[Tuple[UserProfileSchema, List[str], float]] = []

        for user in potential_users:
            try:
                # Calculate skill match score
                matched_skills, skill_score = self._calculate_skill_match_score(
                    user_key_skills=user.key_skills or [], 
                    opp_key_skills=normalized_opp_skills,
                    user_tech_skills=user.technical_skills or [],
                    opp_tech_skills=getattr(opportunity, 'technical_skills', [])
                )

                logger.debug(
                    f"User {user.user_id} skill match: {len(matched_skills)} skills matched, "
                    f"score: {skill_score:.3f}, user_skills: {user.key_skills}"
                )

                # Skip if below minimum skill overlap
                if len(matched_skills) < min_skill_overlap:
                    continue

                # Calculate overall match score (weighted like ranker)
                overall_score = self._calculate_overall_match_score(
                    skill_score=skill_score,
                    user=user,
                    opportunity=opportunity
                )

                user_match_data.append((user, matched_skills, overall_score))

            except Exception as e:
                logger.warning(f"Error calculating match for user {user.user_id}: {e}")
                continue

        # Filter by location and minimum score
        filtered_matches = []
        for user, matched_skills, score in user_match_data:
            try:
                # Check location compatibility
                location_match = await self._is_location_compatible(
                    user, opportunity, session
                )

                if location_match:
                    filtered_matches.append((user, matched_skills, score))
                else:
                    logger.debug(f"User {user.user_id} filtered out by location")

            except Exception as e:
                logger.warning(f"Error checking location for user {user.user_id}: {e}")
                # On location check error, include user to be safe
                filtered_matches.append((user, matched_skills, score))

        # Rank by relevance score
        if rank_by_relevance and filtered_matches:
            filtered_matches.sort(key=lambda x: x[2], reverse=True)

        logger.info(
            f"Matched {len(filtered_matches)} users for opportunity "
            f"(from {len(potential_users)} potential users)"
        )

        return filtered_matches

    def _calculate_skill_match_score(
        self,
        user_key_skills: List[str],
        opp_key_skills: List[str],
        user_tech_skills: List[str] = [],
        opp_tech_skills: List[str] = []
    ) -> Tuple[List[str], float]:
        """Calculate skill match score between user and opportunity.

        Returns:
            Tuple of (matched_skills, score)
        """
        if not user_key_skills or not opp_key_skills:
            return [], 0.0

        # Normalize skills
        normalized_user_key = [s.lower().strip() for s in user_key_skills if s]
        normalized_user_tech = [s.lower().strip() for s in user_tech_skills if s]
        normalized_opp_key = [s.lower().strip() for s in opp_key_skills if s]
        normalized_opp_tech = [s.lower().strip() for s in opp_tech_skills if s]

        # Find key skill matches
        matched_key_skills = []
        for opp_skill in normalized_opp_key:
            if opp_skill in normalized_user_key:
                matched_key_skills.append(opp_skill)

        if not matched_key_skills:
            return [], 0.0

        key_coverage = len(matched_key_skills) / len(normalized_opp_key)
        
        # Find technical skill matches
        matched_tech_skills = []
        tech_coverage = 0.0
        if normalized_user_tech and normalized_opp_tech:
            for opp_skill in normalized_opp_tech:
                if opp_skill in normalized_user_tech:
                    matched_tech_skills.append(opp_skill)
            
            if normalized_opp_tech:
                tech_coverage = len(matched_tech_skills) / len(normalized_opp_tech)

        # Combined score (weighted like ranker)
        if normalized_user_tech:
            if normalized_opp_tech:
                score = (0.5 * key_coverage) + (0.5 * tech_coverage)
            else:
                score = key_coverage
        else:
            score = key_coverage

        return matched_key_skills + matched_tech_skills, min(score, 1.0)

    def _calculate_overall_match_score(
        self,
        skill_score: float,
        user: UserProfileSchema,
        opportunity: OpportunitySchema
    ) -> float:
        """Calculate overall match score using weighted factors."""

        # Base score on skill match (similar to ranker weights)
        base_score = skill_score * 0.7  # 70% weight on skills

        # Quality signals (like ranker)
        quality_score = 0.0
        if opportunity.is_featured:
            quality_score += 0.15
        if opportunity.is_verified:
            quality_score += 0.10
        if opportunity.exclusive:
            quality_score += 0.05

        # Reward factor (simplified)
        reward_score = 0.0
        if opportunity.reward_amount and opportunity.reward_amount > 0:
            reward_score = min(opportunity.reward_amount / 1000.0, 0.15)  # Cap at 15%

        total_score = base_score + quality_score + reward_score
        return min(total_score, 1.0)

    async def _is_location_compatible(
        self,
        user: UserProfileSchema,
        opportunity: OpportunitySchema,
        session: AsyncSession | None = None
    ) -> bool:
        """Check if user location is compatible with opportunity location."""
        try:
            
            # 1. Check current location (most relevant)
            is_current_match = await RankerLocationMatcher.is_location_match(
                user_city=user.current_city or "",
                user_country=user.current_country or "",
                opp_location=opportunity.location or "",
                opp_type=opportunity.opportunity_type or "",
                is_big=opportunity.is_big or False
            )
            
            if is_current_match:
                return True
                
            # 2. Check base location (fallback)
            is_base_match = await RankerLocationMatcher.is_location_match(
                user_city=user.city or "",
                user_country=user.country or "",
                opp_location=opportunity.location or "",
                opp_type=opportunity.opportunity_type or "",
                is_big=opportunity.is_big or False
            )
            
            return is_base_match
        except Exception as e:
            logger.warning(f"Location check failed for user {user.user_id}: {e}")
            return True
