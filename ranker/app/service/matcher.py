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
    ) -> List[Tuple[UserProfileSchema, List[str]]]:
        """Match an opportunity with capable users and return matched skills.
        
        Args:
            opportunity: The opportunity to match
            min_skill_overlap: Minimum number of matching skills required
            rank_by_relevance: If True, rank users by number of matching skills
            session: Optional database session
            
        Returns:
            List of tuples (user, matched_skills), ranked by relevance
        """
        logger.info(
            f"Matching opportunity '{opportunity.title}' | "
            f"Required skills: {opportunity.key_skills}"
        )
        
        if not opportunity.key_skills:
            logger.warning(f"No key skills for opportunity '{opportunity.title}'")
            return []
        
        # Normalize skills
        normalized_skills = [s.lower().strip() for s in opportunity.key_skills if s]
        
        # Get users for each skill
        user_skill_map: Dict[str, List[str]] = {}  # user_id -> matching skills
        
        for skill in normalized_skills:
            try:
                users = await self.users_repo.get_users_by_skill(skill, session=session)
                logger.debug(f"Found {len(users)} users for skill '{skill}'")
                
                for user in users:
                    uid = str(user.user_id)
                    if uid not in user_skill_map:
                        user_skill_map[uid] = []
                    if skill not in user_skill_map[uid]:
                        user_skill_map[uid].append(skill)
                        
            except Exception as e:
                logger.error(f"Error fetching users for skill '{skill}': {e}")
                continue
        
        # Filter by minimum skill overlap
        qualified_user_ids = [
            user_id for user_id, skills in user_skill_map.items()
            if len(skills) >= min_skill_overlap
        ]
        
        logger.info(
            f"Found {len(user_skill_map)} unique users, "
            f"{len(qualified_user_ids)} meet minimum overlap"
        )
        
        if not qualified_user_ids:
            return []
        
        # Fetch full user profiles
        user_skill_pairs: List[Tuple[UserProfileSchema, List[str]]] = []
        for user_id in qualified_user_ids:
            try:
                user = await self.users_repo.get_by_user_id(user_id, session=session)
                if user:
                    matched_skills = user_skill_map.get(user_id, [])
                    user_skill_pairs.append((user, matched_skills))
            except Exception as e:
                logger.warning(f"Could not fetch profile for user {user_id}: {e}")
                continue
        
        # Rank by relevance
        if rank_by_relevance and user_skill_pairs:
            user_skill_pairs.sort(key=lambda x: len(x[1]), reverse=True)
        
        logger.info(f"Matched {len(user_skill_pairs)} users for opportunity")
        return user_skill_pairs
