from typing import List, Dict, Tuple

from app.core.logging import logger
from app.service.users.profile import UsersProfileService
from app.static.key_skills import AVAILABLE_KEY_SKILLS
from app.schemas.users_profile import UserProfileSchema
from app.schemas.opportunity import OpportunitySchema


class OpportunityMatcher:
    """
    Production-grade service for matching opportunities with capable users.
    
    Features:
    - Skill-based matching with validation
    - Deduplication of users
    - Relevance scoring for each user-opportunity pair
    - Ranked results (best matches first)
    """
    
    def __init__(self):
        self.users_profile_service = UsersProfileService()
        logger.info("Initialized OpportunityMatcher with enhanced matching algorithm")

    async def match_opportunity_with_users_by_key_skills(
        self,
        opportunity: OpportunitySchema,
        min_skill_overlap: int = 1,
        rank_by_relevance: bool = True
    ) -> List[UserProfileSchema]:
        """
        Match an opportunity with capable users based on key skills.
        
        Args:
            opportunity: The opportunity to match
            min_skill_overlap: Minimum number of matching skills required (default: 1)
            rank_by_relevance: If True, rank users by number of matching skills (default: True)
            
        Returns:
            List of capable users, optionally ranked by relevance
        """
        logger.info(
            f"Matching opportunity '{opportunity.title}' with users "
            f"(min_overlap: {min_skill_overlap}, ranked: {rank_by_relevance})"
        )
        
        # Validate and normalize key skills
        validated_key_skills = self._validate_and_normalize_skills(opportunity.key_skills)
        opportunity.key_skills = validated_key_skills
        
        if not validated_key_skills:
            logger.warning(f"No valid skills for opportunity '{opportunity.title}', returning empty list")
            return []
        
        # Get users for each key skill (with deduplication)
        user_skill_map: Dict[str, List[str]] = {}  # user_id -> list of matching skills
        
        for key_skill in validated_key_skills:
            try:
                users = await self.users_profile_service.get_users_by_skill(key_skill)
                logger.debug(f"Found {len(users)} users for skill '{key_skill}'")
                
                for user in users:
                    if user.id not in user_skill_map:
                        user_skill_map[user.id] = []
                    user_skill_map[user.id].append(key_skill)
                    
            except Exception as e:
                logger.error(f"Error fetching users for skill '{key_skill}': {e}")
                continue
        
        # Filter users by minimum skill overlap
        qualified_user_ids = [
            user_id for user_id, skills in user_skill_map.items()
            if len(skills) >= min_skill_overlap
        ]
        
        logger.info(
            f"Found {len(user_skill_map)} unique users, "
            f"{len(qualified_user_ids)} meet minimum overlap requirement"
        )
        
        if not qualified_user_ids:
            return []
        
        # Fetch full user profiles
        capable_users = []
        for user_id in qualified_user_ids:
            try:
                user_profile = await self.users_profile_service.get_user_profile(user_id)
                capable_users.append(user_profile)
            except Exception as e:
                logger.warning(f"Could not fetch profile for user {user_id}: {e}")
                continue
        
        # Rank by relevance if requested
        if rank_by_relevance and capable_users:
            capable_users = self._rank_users_by_relevance(
                capable_users,
                user_skill_map,
                validated_key_skills
            )
            logger.info(f"Ranked {len(capable_users)} users by relevance")
        
        logger.info(
            f"Successfully matched {len(capable_users)} capable users "
            f"for opportunity '{opportunity.title}'"
        )
        return capable_users
    
    def _validate_and_normalize_skills(self, skills: List[str]) -> List[str]:
        """
        Validate and normalize skill list.
        
        - Strips whitespace
        - Validates against available skills
        - Defaults invalid skills to 'other'
        - Removes duplicates
        
        Returns:
            List of validated, normalized skills
        """
        validated = []
        seen = set()
        
        for skill in skills:
            normalized = skill.strip()
            
            # Skip duplicates
            if normalized in seen:
                continue
            
            # Validate against available skills
            if normalized not in AVAILABLE_KEY_SKILLS:
                logger.warning(f"Invalid skill '{normalized}', defaulting to 'other'")
                normalized = "other"
            
            if normalized not in seen:
                validated.append(normalized)
                seen.add(normalized)
        
        return validated
    
    def _rank_users_by_relevance(
        self,
        users: List[UserProfileSchema],
        user_skill_map: Dict[str, List[str]],
        opportunity_skills: List[str]
    ) -> List[UserProfileSchema]:
        """
        Rank users by relevance to opportunity.
        
        Scoring factors:
        1. Number of matching skills (primary)
        2. Percentage of required skills covered (secondary)
        
        Returns:
            Sorted list of users (most relevant first)
        """
        user_scores: List[Tuple[UserProfileSchema, float]] = []
        
        for user in users:
            matching_skills = user_skill_map.get(user.id, [])
            num_matches = len(matching_skills)
            
            # Coverage: What percentage of required skills does user have?
            coverage = num_matches / len(opportunity_skills) if opportunity_skills else 0.0
            
            # Simple weighted score: prioritize match count, then coverage
            score = num_matches * 10.0 + coverage
            
            user_scores.append((user, score))
        
        # Sort by score (descending)
        user_scores.sort(key=lambda x: x[1], reverse=True)
        
        # Log top matches for debugging
        if user_scores:
            top_score = user_scores[0][1]
            logger.debug(
                f"Top match - User: {user_scores[0][0].id}, "
                f"Score: {top_score:.2f}, "
                f"Skills: {len(user_skill_map.get(user_scores[0][0].id, []))}"
            )
        
        return [user for user, _ in user_scores] 