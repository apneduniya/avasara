"""
Trending score calculator for opportunities.
"""

import logging

from shared.constants.timestamp import UTCDateTime, utc_now, ensure_utc

logger = logging.getLogger(__name__)


class TrendingCalculator:
    """Service for calculating trending scores using multi-signal algorithm."""
    
    # Algorithm weights
    ENGAGEMENT_WEIGHT = 0.4
    QUALITY_WEIGHT = 0.25
    RECENCY_WEIGHT = 0.2
    URGENCY_WEIGHT = 0.1
    DIVERSITY_WEIGHT = 0.05
    
    def calculate_trending_score(self, opportunity) -> float:
        """
        Calculate trending score using multi-signal algorithm.
        
        Args:
            opportunity: Opportunity ORM entity
            
        Returns:
            Trending score between 0.0 and 1.0
        """
        try:
            engagement_score = self._calculate_engagement_score(opportunity)
            quality_multiplier = self._calculate_quality_multiplier(opportunity)
            recency_score = self._calculate_recency_decay(opportunity)
            urgency_boost = self._calculate_urgency_boost(opportunity)
            
            trending_score = (
                engagement_score * self.ENGAGEMENT_WEIGHT +
                quality_multiplier * self.QUALITY_WEIGHT +
                recency_score * self.RECENCY_WEIGHT +
                urgency_boost * self.URGENCY_WEIGHT +
                self.DIVERSITY_WEIGHT
            )
            
            return max(0.0, min(1.0, trending_score))
            
        except Exception as e:
            logger.error(f"Error calculating trending score: {e}")
            return 0.0
    
    def _calculate_engagement_score(self, opportunity) -> float:
        """Calculate engagement score from user interactions."""
        likes = max(0, getattr(opportunity, 'like_count', 0) or 0)
        bookmarks = max(0, getattr(opportunity, 'bookmark_count', 0) or 0)
        views = max(0, getattr(opportunity, 'view_count', 0) or 0)
        dislikes = max(0, getattr(opportunity, 'dislike_count', 0) or 0)
        total_interactions = max(0, getattr(opportunity, 'interaction_count', 0) or 0)
        
        if total_interactions == 0:
            return 0.1  # Base score for new opportunities
        
        engagement_raw = (
            (bookmarks * 5.0) +        # Strongest positive signal
            (likes * 2.0) +           # Moderate positive signal
            (views * 0.1) +           # Volume signal
            (dislikes * -1.5) +       # Negative penalty
            (total_interactions * 0.5) # General activity bonus
        )
        
        engagement_score = engagement_raw / max(1, total_interactions)
        return max(0.0, min(1.0, engagement_score))
    
    def _calculate_quality_multiplier(self, opportunity) -> float:
        """Calculate quality multiplier from opportunity attributes."""
        multiplier = 1.0
        
        if getattr(opportunity, 'is_verified', False):
            multiplier += 0.3
        if getattr(opportunity, 'is_featured', False):
            multiplier += 0.2
        if getattr(opportunity, 'is_big', False):
            multiplier += 0.4
        if getattr(opportunity, 'exclusive', False):
            multiplier += 0.1
        
        reward_amount = getattr(opportunity, 'reward_amount', 0) or 0
        if reward_amount >= 20000:
            multiplier += 0.3
        elif reward_amount >= 5000:
            multiplier += 0.2
        elif reward_amount >= 1000:
            multiplier += 0.1
        
        return multiplier
    
    def _calculate_recency_decay(self, opportunity) -> float:
        """Calculate recency decay score with exponential falloff."""
        created_at = getattr(opportunity, 'created_at', utc_now())
        
        # Ensure timezone consistency
        now = utc_now()
        if created_at.tzinfo is None:
            created_at = ensure_utc(created_at)
        
        hours_since_created = (now - created_at).total_seconds() / 3600
        
        recency_score = 1.0 / (1.0 + (hours_since_created / 24.0) ** 1.5)
        return max(0.0, min(1.0, recency_score))
    
    def _calculate_urgency_boost(self, opportunity) -> float:
        """Calculate urgency boost based on deadline proximity."""
        deadline = getattr(opportunity, 'deadline', None)
        if not deadline:
            return 0.0
        
        # Ensure timezone consistency
        now = utc_now()
        if deadline.tzinfo is None:
            deadline = ensure_utc(deadline)
        
        days_until_deadline = (deadline - now).days
        
        if days_until_deadline <= 0:
            return 0.0
        elif days_until_deadline <= 7:
            return 0.2
        elif days_until_deadline <= 30:
            return 0.1
        else:
            return 0.05
