from typing import List, Dict, Tuple

from app.core.logging import logger
from app.service.users.profile import UsersProfileService
from shared.constants.skills import AVAILABLE_KEY_SKILLS
from shared.utils.skills import normalize_skill, is_skill_match
from shared.schemas.users_profile import UserProfileSchema
from shared.schemas.opportunity import OpportunitySchema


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
        min_skill_overlap: int = 2,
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
                    # Use user.user_id (auth user ID) instead of user.id (database ID)
                    if user.user_id not in user_skill_map:
                        user_skill_map[user.user_id] = []
                    user_skill_map[user.user_id].append(key_skill)
                    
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
        - Normalizes using skill synonyms
        - Validates against available skills
        - Defaults invalid skills to 'other'
        - Removes duplicates
        
        Returns:
            List of validated, normalized skills
        """
        validated = []
        seen = set()
        
        for skill in skills:
            # Normalize using skill synonyms
            normalized = normalize_skill(skill)
            
            # Skip duplicates
            if normalized in seen:
                continue
            
            # Validate against available skills (after normalization)
            if normalized not in AVAILABLE_KEY_SKILLS:
                # Try fuzzy matching with available skills
                matched = False
                for available_skill in AVAILABLE_KEY_SKILLS:
                    if is_skill_match(normalized, available_skill, threshold=0.8):
                        normalized = available_skill
                        matched = True
                        break
                
                if not matched:
                    logger.warning(f"Invalid skill '{skill}' (normalized: '{normalized}'), defaulting to 'other'")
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
            # Use user.user_id (auth user ID) instead of user.id (database ID)
            matching_skills = user_skill_map.get(user.user_id, [])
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
                f"Top match - User: {user_scores[0][0].user_id}, "
                f"Score: {top_score:.2f}, "
                f"Skills: {len(user_skill_map.get(user_scores[0][0].user_id, []))}"
            )
        
        return [user for user, _ in user_scores]
    
    async def match_opportunity_with_users_and_skills(
        self,
        opportunity: OpportunitySchema,
        min_skill_overlap: int = 2,
        rank_by_relevance: bool = True
    ) -> List[Tuple[UserProfileSchema, List[str]]]:
        """
        Match an opportunity with capable users and return matched skills for each user.
        
        Args:
            opportunity: The opportunity to match
            min_skill_overlap: Minimum number of matching skills required (default: 1)
            rank_by_relevance: If True, rank users by number of matching skills (default: True)
            
        Returns:
            List of tuples (user, matched_skills), optionally ranked by relevance
        """
        logger.info(
            f"Matching opportunity '{opportunity.title}' with users (with skills) "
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
                    # Use user.user_id (auth user ID) instead of user.id (database ID)
                    if user.user_id not in user_skill_map:
                        user_skill_map[user.user_id] = []
                    user_skill_map[user.user_id].append(key_skill)
                    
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
        
        # Fetch full user profiles with matched skills
        user_skill_pairs: List[Tuple[UserProfileSchema, List[str]]] = []
        for user_id in qualified_user_ids:
            try:
                user_profile = await self.users_profile_service.get_user_profile(user_id)
                matched_skills = user_skill_map.get(user_id, [])
                user_skill_pairs.append((user_profile, matched_skills))
            except Exception as e:
                logger.warning(f"Could not fetch profile for user {user_id}: {e}")
                continue
        
        # Rank by relevance if requested
        if rank_by_relevance and user_skill_pairs:
            user_skill_pairs = self._rank_user_skill_pairs_by_relevance(
                user_skill_pairs,
                validated_key_skills
            )
            logger.info(f"Ranked {len(user_skill_pairs)} users by relevance")
        
        logger.info(
            f"Successfully matched {len(user_skill_pairs)} capable users "
            f"for opportunity '{opportunity.title}'"
        )
        return user_skill_pairs
    
    def _rank_user_skill_pairs_by_relevance(
        self,
        user_skill_pairs: List[Tuple[UserProfileSchema, List[str]]],
        opportunity_skills: List[str]
    ) -> List[Tuple[UserProfileSchema, List[str]]]:
        """
        Rank user-skill pairs by relevance to opportunity.
        
        Returns:
            Sorted list of (user, matched_skills) tuples (most relevant first)
        """
        scored_pairs: List[Tuple[Tuple[UserProfileSchema, List[str]], float]] = []
        
        for user, matched_skills in user_skill_pairs:
            num_matches = len(matched_skills)
            coverage = num_matches / len(opportunity_skills) if opportunity_skills else 0.0
            score = num_matches * 10.0 + coverage
            scored_pairs.append(((user, matched_skills), score))
        
        # Sort by score (descending)
        scored_pairs.sort(key=lambda x: x[1], reverse=True)
        
        return [pair for pair, _ in scored_pairs] 