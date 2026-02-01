"""
Opportunity ranker service.

Ranks opportunities by relevance to a user.
"""

import logging
import math
from typing import List, Dict, Optional

from shared.schemas.opportunity import OpportunitySchema
from shared.constants.timestamp import UTCDateTime, utc_now, ensure_utc

logger = logging.getLogger(__name__)


class OpportunityRanker:
    """Ranks opportunities by relevance to user."""
    
    # Scoring weights
    WEIGHT_SKILL_MATCH = 0.40
    WEIGHT_FRESHNESS = 0.15
    WEIGHT_DEADLINE = 0.15
    WEIGHT_QUALITY = 0.20
    WEIGHT_REWARD = 0.10
    
    def __init__(self):
        logger.info("Initialized OpportunityRanker")
    
    def rank_opportunities(
        self,
        opportunities: List[OpportunitySchema],
        user_key_skills: List[str],
        user_tech_skills: List[str] = []
    ) -> List[OpportunitySchema]:
        """Rank opportunities by relevance to user.
        
        Args:
            opportunities: List of opportunities to rank
            user_key_skills: User's broad key skills
            user_tech_skills: User's specific technical skills
            
        Returns:
            Sorted list of opportunities (best first)
        """
        if not opportunities:
            return []
        
        if not user_key_skills and not user_tech_skills:
            logger.warning("No user skills provided")
            return opportunities
        
        # Normalize skills
        user_key_skills_normalized = [s.lower().strip() for s in user_key_skills]
        user_tech_skills_normalized = [s.lower().strip() for s in user_tech_skills]
        
        # Calculate reward statistics
        reward_stats = self._calculate_reward_statistics(opportunities)
        
        # Score each opportunity
        scored = []
        for opp in opportunities:
            try:
                score = self._calculate_score(
                    opp, 
                    user_key_skills_normalized, 
                    user_tech_skills_normalized,
                    reward_stats
                )
                # Store score in opportunity for later retrieval
                setattr(opp, "_relevance_score", score)
                scored.append((opp, score))
            except Exception as e:
                logger.warning(f"Error scoring '{opp.title}': {e}")
                setattr(opp, "_relevance_score", 0.5)
                scored.append((opp, 0.5))
        
        # Sort by score (descending)
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return [opp for opp, _ in scored]
    
    def _calculate_score(
        self,
        opportunity: OpportunitySchema,
        user_key_skills: List[str],
        user_tech_skills: List[str],
        reward_stats: Dict[str, float]
    ) -> float:
        """Calculate relevance score for an opportunity."""
        
        skill_score = self._skill_score(
            opportunity.key_skills, 
            user_key_skills,
            opportunity.technical_skills,
            user_tech_skills
        )
        freshness_score = self._freshness_score(opportunity.created_at)
        deadline_score = self._deadline_score(opportunity.deadline)
        quality_score = self._quality_score(
            opportunity.is_featured or False,
            opportunity.is_verified or False,
            opportunity.exclusive or False
        )
        reward_score = self._reward_score(opportunity.reward_amount, reward_stats)
        
        total = (
            self.WEIGHT_SKILL_MATCH * skill_score +
            self.WEIGHT_FRESHNESS * freshness_score +
            self.WEIGHT_DEADLINE * deadline_score +
            self.WEIGHT_QUALITY * quality_score +
            self.WEIGHT_REWARD * reward_score
        )
        
        return total
    
    def _skill_score(
        self, 
        opp_key_skills: List[str], 
        user_key_skills: List[str],
        opp_tech_skills: List[str] = [],
        user_tech_skills: List[str] = []
    ) -> float:
        """Calculate skill match score with technical skills boost."""
        # 1. Broad key skills match (coverage)
        key_coverage = 0.1
        if opp_key_skills:
            opp_key_normalized = [s.lower().strip() for s in opp_key_skills]
            key_matches = set(user_key_skills) & set(opp_key_normalized)
            if key_matches:
                key_coverage = len(key_matches) / len(opp_key_normalized)
        
        # 2. Specific technical skills match (coverage)
        tech_coverage = 0.0
        if user_tech_skills and opp_tech_skills:
            opp_tech_normalized = [s.lower().strip() for s in opp_tech_skills]
            tech_matches = set(user_tech_skills) & set(opp_tech_normalized)
            if tech_matches:
                tech_coverage = len(tech_matches) / len(opp_tech_normalized)
        
        # 3. Combined score with graceful fallback
        # If user has tech skills, we give them 50% weight. 
        # If not, we rely 100% on key skills.
        if user_tech_skills:
            # Only use tech coverage if opportunity also has tech skills listed
            if opp_tech_skills:
                combined_score = (0.5 * key_coverage) + (0.5 * tech_coverage)
            else:
                # User has tech skills but opp doesn't listed any, fallback to key skills
                combined_score = key_coverage
        else:
            # User doesn't have tech skills, rely on key skills
            combined_score = key_coverage
            
        return min(combined_score, 1.0)
    
    def _freshness_score(self, created_at: Optional[UTCDateTime]) -> float:
        """Calculate freshness score (newer = higher)."""
        if not created_at:
            return 0.5
        
        try:
            now = utc_now()
            if created_at.tzinfo is None:
                created_at = ensure_utc(created_at)
            
            age_days = (now - created_at).total_seconds() / 86400
            # Exponential decay with 7-day half-life
            score = math.pow(0.5, age_days / 7.0)
            return max(0.1, min(score, 1.0))
        except Exception:
            return 0.5
    
    def _deadline_score(self, deadline: Optional[UTCDateTime]) -> float:
        """Calculate deadline urgency score."""
        if not deadline:
            return 0.5
        
        try:
            now = utc_now()
            if deadline.tzinfo is None:
                deadline = ensure_utc(deadline)
            
            days_left = (deadline - now).total_seconds() / 86400
            
            if days_left < 0:
                return 0.0
            elif days_left <= 3:
                return 0.95
            elif days_left <= 7:
                return 0.8
            elif days_left <= 14:
                return 0.6
            else:
                return 0.4
        except Exception:
            return 0.5
    
    def _quality_score(
        self,
        is_featured: bool,
        is_verified: bool,
        is_exclusive: bool
    ) -> float:
        """Calculate quality signal score."""
        base = 0.5
        multiplier = 1.0
        
        if is_featured:
            multiplier *= 1.5
        if is_verified:
            multiplier *= 1.3
        if is_exclusive:
            multiplier *= 1.2
        
        return min(base * multiplier, 1.0)
    
    def _reward_score(
        self,
        reward: Optional[float],
        stats: Dict[str, float]
    ) -> float:
        """Calculate reward value score."""
        if not reward or reward <= 0:
            return 0.3
        
        mean = stats.get('mean', 0)
        std = stats.get('std', 1)
        
        if std == 0:
            return 0.5
        
        try:
            log_amount = math.log(reward + 1)
            log_mean = math.log(mean + 1)
            z = (log_amount - log_mean) / (math.log(std + 1) or 1)
            score = 1.0 / (1.0 + math.exp(-z))
            return max(0.1, min(score, 1.0))
        except Exception:
            return 0.5
    
    def _calculate_reward_statistics(
        self,
        opportunities: List[OpportunitySchema]
    ) -> Dict[str, float]:
        """Calculate reward statistics."""
        rewards = [
            o.reward_amount for o in opportunities
            if o.reward_amount and o.reward_amount > 0
        ]
        
        if not rewards:
            return {'mean': 0.0, 'std': 1.0}
        
        mean = sum(rewards) / len(rewards)
        variance = sum((r - mean) ** 2 for r in rewards) / len(rewards)
        std = math.sqrt(variance) if variance > 0 else 1.0
        
        return {'mean': mean, 'std': std}
