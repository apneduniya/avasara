"""
Opportunity Ranker Service.

Implements personalized ranking algorithm for opportunities.
"""

import logging
from typing import List, Dict, Any, Set, Optional, cast
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass

from shared.models.opportunity import OpportunityOrm
from shared.models.user_opportunity_interaction import UserOpportunityInteractionOrm

logger = logging.getLogger(__name__)


@dataclass
class RankingWeights:
    """Configurable weights for ranking algorithm (must sum to 1.0)"""
    skill_match: float = 0.35      # How well skills align
    freshness: float = 0.13        # How recent the opportunity is
    deadline_urgency: float = 0.14 # How soon it expires
    quality_signals: float = 0.19  # Featured, verified, exclusive
    reward_value: float = 0.10     # Normalized reward amount
    company_presence: float = 0.05 # Has logo/branding
    feedback_similarity: float = 0.05  # Similar to liked opportunities
    view_history: float = 0.03     # Similar to viewed opportunities


@dataclass
class FeedbackPatterns:
    """Extracted patterns from user's negative feedback."""
    disliked_types: Set[str]
    disliked_platforms: Set[str]
    disliked_skills: Set[str]
    disliked_reward_ranges: List[tuple]  # List of (min, max) ranges


class OpportunityRanker:
    """
    Personalized opportunity ranking service.
    
    Scores opportunities based on:
    1. Skill alignment (35%)
    2. Content freshness (13%)
    3. Deadline urgency (14%)
    4. Quality signals (19%)
    5. Reward value (10%)
    6. Company presence (5%)
    7. Feedback patterns (5%)
    8. View history (3%)
    
    Then applies penalties based on negative feedback patterns.
    """
    
    def __init__(self, weights: Optional[RankingWeights] = None):
        self.weights = weights or RankingWeights()
    
    def rank_opportunities(
        self,
        opportunities: List[OpportunityOrm],
        user_skills: List[str],
        liked_opportunity_ids: Set[str],
        viewed_opportunity_ids: Set[str],
        feedback_patterns: Optional[FeedbackPatterns] = None
    ) -> List[OpportunityOrm]:
        """
        Rank opportunities based on personalization factors.
        
        Args:
            opportunities: List of opportunities to rank
            user_skills: User's key skills
            liked_opportunity_ids: IDs of opportunities user has liked
            viewed_opportunity_ids: IDs of opportunities user has viewed
            feedback_patterns: Extracted negative feedback patterns
            
        Returns:
            Sorted list of opportunities (highest score first)
        """
        if not opportunities:
            return []
        
        # Normalize user skills for matching
        normalized_skills = {s.lower() for s in user_skills}
        
        # Calculate median reward for normalization
        rewards = [cast(float, o.reward_amount) for o in opportunities if cast(float, o.reward_amount)]
        median_reward = self._calculate_median(rewards) if rewards else 0
        
        # Score each opportunity
        scored = []
        for opp in opportunities:
            score = self._calculate_score(
                opp,
                normalized_skills,
                liked_opportunity_ids,
                viewed_opportunity_ids,
                median_reward
            )
            
            # Apply feedback penalties
            if feedback_patterns:
                score = self._apply_feedback_penalties(opp, score, feedback_patterns)
            
            scored.append((opp, score))
        
        # Sort by score descending
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return [opp for opp, _ in scored]
    
    def _calculate_score(
        self,
        opp: OpportunityOrm,
        user_skills: Set[str],
        liked_ids: Set[str],
        viewed_ids: Set[str],
        median_reward: float
    ) -> float:
        """Calculate composite score for an opportunity."""
        
        # 1. Skill Match (35%)
        opp_skills = {s.lower() for s in (cast(str, opp.key_skills).split(",") if cast(str, opp.key_skills) else [])}
        if opp_skills and user_skills:
            skill_overlap = len(opp_skills & user_skills)
            skill_score = min(skill_overlap / max(len(user_skills), 1), 1.0)
        else:
            skill_score = 0.0
        
        # 2. Freshness (13%) - exponential decay over 30 days
        now = datetime.now(timezone.utc)
        if opp.created_at:
            days_old = (now - opp.created_at).days
            freshness_score = max(0, 1 - (days_old / 30))
        else:
            freshness_score = 0.5
        
        # 3. Deadline Urgency (14%) - higher for expiring soon
        if cast(datetime, opp.deadline):
            days_until = (opp.deadline - now).days
            if days_until < 0:
                urgency_score = 0.0  # Expired
            elif days_until <= 7:
                urgency_score = 1.0  # Very urgent
            elif days_until <= 14:
                urgency_score = 0.8
            elif days_until <= 30:
                urgency_score = 0.5
            else:
                urgency_score = 0.3
        else:
            urgency_score = 0.4  # No deadline = moderate urgency
        
        # 4. Quality Signals (19%)
        quality_score = 0.0
        if cast(bool, opp.is_featured):
            quality_score += 0.5
        if cast(bool, opp.is_verified):
            quality_score += 0.3
        if cast(bool, opp.exclusive):
            quality_score += 0.2
        quality_score = min(quality_score, 1.0)
        
        # 5. Reward Value (10%)
        if cast(float, opp.reward_amount) and median_reward > 0:
            reward_score = min(cast(float, opp.reward_amount) / (median_reward * 2), 1.0)
        else:
            reward_score = 0.3  # No reward info = average
        
        # 6. Company Presence (5%)
        presence_score = 0.5
        if cast(str, opp.company_logo):
            presence_score = 1.0
        if cast(str, opp.company_name):
            presence_score += 0.3
        presence_score = min(presence_score, 1.0)
        
        # 7. Feedback Similarity (5%) - similar to liked opportunities
        opp_id_str = str(opp.id)
        if opp_id_str in liked_ids:
            feedback_score = 1.0  # Already liked = max boost
        elif liked_ids:
            feedback_score = 0.5  # Has liked similar items
        else:
            feedback_score = 0.3  # No history
        
        # 8. View History (3%)
        if opp_id_str in viewed_ids:
            view_score = 0.8  # Previously viewed = interest signal
        else:
            view_score = 0.5  # Not viewed
        
        # Weighted combination
        total = (
            skill_score * self.weights.skill_match +
            freshness_score * self.weights.freshness +
            urgency_score * self.weights.deadline_urgency +
            quality_score * self.weights.quality_signals +
            reward_score * self.weights.reward_value +
            presence_score * self.weights.company_presence +
            feedback_score * self.weights.feedback_similarity +
            view_score * self.weights.view_history
        )
        
        return total
    
    def _apply_feedback_penalties(
        self,
        opp: OpportunityOrm,
        score: float,
        patterns: FeedbackPatterns
    ) -> float:
        """Apply penalties based on negative feedback patterns."""
        
        # Penalty for disliked opportunity types
        if cast(str, opp.opportunity_type) and cast(str, opp.opportunity_type).lower() in patterns.disliked_types:
            score *= 0.5
        
        # Penalty for disliked platforms
        if cast(str, opp.platform_name) and cast(str, opp.platform_name).lower() in patterns.disliked_platforms:
            score *= 0.7
        
        # Penalty for opportunities with disliked skills
        opp_skills = {s.lower() for s in (opp.key_skills or [])}
        if opp_skills & patterns.disliked_skills:
            score *= 0.8
        
        # Penalty for disliked reward ranges
        if cast(float, opp.reward_amount):
            for min_r, max_r in patterns.disliked_reward_ranges:
                if min_r <= opp.reward_amount <= max_r:
                    score *= 0.6
                    break
        
        return score
    
    def _calculate_median(self, values: List[float]) -> float:
        """Calculate median of a list of values."""
        if not values:
            return 0.0
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        if n % 2 == 0:
            return (sorted_vals[n//2 - 1] + sorted_vals[n//2]) / 2
        return sorted_vals[n//2]
    
    @staticmethod
    def extract_feedback_patterns(
        dislikes: List[UserOpportunityInteractionOrm],
        opportunities: Dict[str, OpportunityOrm]
    ) -> FeedbackPatterns:
        """
        Extract patterns from user's dislike history.
        
        Args:
            dislikes: List of dislike interactions
            opportunities: Map of opportunity_id -> OpportunityOrm
            
        Returns:
            Extracted feedback patterns
        """
        disliked_types: Set[str] = set()
        disliked_platforms: Set[str] = set()
        disliked_skills: Set[str] = set()
        disliked_reward_ranges: List[tuple] = []
        
        for dislike in dislikes:
            opp = opportunities.get(cast(str, dislike.opportunity_id))
            if not opp:
                continue
            
            # Track disliked types
            if cast(str, opp.opportunity_type):
                disliked_types.add(opp.opportunity_type.lower())
            
            # Track disliked platforms
            if cast(str, opp.platform_name):
                disliked_platforms.add(opp.platform_name.lower())
            
            # Track disliked skills (from "not_my_skillset" reason)
            if cast(str, dislike.dislike_reason) == "not_my_skillset":
                for skill in (opp.key_skills or []):
                    disliked_skills.add(skill.lower())
            
            # Track disliked reward ranges
            if cast(float, opp.reward_amount):
                # Create a range around the disliked reward
                min_r = cast(float, opp.reward_amount) * 0.8
                max_r = cast(float, opp.reward_amount) * 1.2
                disliked_reward_ranges.append((min_r, max_r))
        
        return FeedbackPatterns(
            disliked_types=disliked_types,
            disliked_platforms=disliked_platforms,
            disliked_skills=disliked_skills,
            disliked_reward_ranges=disliked_reward_ranges
        )
