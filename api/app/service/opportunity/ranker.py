from typing import List, Dict, Optional
from datetime import datetime, timezone
import math

from app.core.logging import logger
from shared.schemas.opportunity import OpportunitySchema


class OpportunityRanker:
    """
    Opportunity ranking system for personalized recommendations.
    
    Scoring Factors:
    1. Skill Match (35%) - How well user skills align with opportunity requirements
    2. Freshness (13%) - Newer opportunities ranked higher
    3. Deadline Urgency (14%) - Opportunities expiring soon get priority
    4. Quality Signals (19%) - Featured, verified, exclusive opportunities
    5. Reward Value (10%) - Normalized reward amount consideration
    6. Company Logo (5%) - Opportunities with company logos get slight boost
    7. User Feedback (5%) - Boost opportunities similar to ones user liked
    8. View History (3%) - Boost opportunities similar to ones user has viewed
    """
    
    # Scoring weights (must sum to 1.0)
    WEIGHT_SKILL_MATCH = 0.35
    WEIGHT_FRESHNESS = 0.13 
    WEIGHT_DEADLINE = 0.14
    WEIGHT_QUALITY = 0.19
    WEIGHT_REWARD = 0.10
    WEIGHT_COMPANY_LOGO = 0.05
    WEIGHT_USER_FEEDBACK = 0.05  # Positive feedback boost
    WEIGHT_VIEW_HISTORY = 0.03  # Boost opportunities similar to ones user has viewed
    
    # Quality signal multipliers
    BOOST_FEATURED = 1.5
    BOOST_VERIFIED = 1.3
    BOOST_EXCLUSIVE = 1.2
    
    def __init__(self):
        logger.info("Initialized OpportunityRanker with production scoring algorithm")
        logger.debug(
            f"Scoring weights - Skill: {self.WEIGHT_SKILL_MATCH}, "
            f"Freshness: {self.WEIGHT_FRESHNESS}, Deadline: {self.WEIGHT_DEADLINE}, "
            f"Quality: {self.WEIGHT_QUALITY}, Reward: {self.WEIGHT_REWARD}, "
            f"Logo: {self.WEIGHT_COMPANY_LOGO}, Feedback: {self.WEIGHT_USER_FEEDBACK}, "
            f"View History: {self.WEIGHT_VIEW_HISTORY}"
        )
    
    def rank_opportunities(
        self,
        opportunities: List[OpportunitySchema],
        user_skills: List[str],
        user_feedback_patterns: Optional[Dict[str, any]] = None,  # type: ignore
        user_positive_feedback: Optional[Dict[str, float]] = None,  # opportunity_id -> similarity score
        viewed_opportunity_similarity: Optional[Dict[str, float]] = None  # opportunity_id -> similarity score to viewed opportunities
    ) -> List[OpportunitySchema]:
        """
        Rank opportunities by relevance to user, returning sorted list (best first).
        
        Args:
            opportunities: List of opportunities to rank
            user_skills: User's skills for matching
            user_feedback_patterns: Optional dict with user's dislike patterns:
                - disliked_types: set of opportunity types
                - disliked_platforms: set of platform names
                - disliked_reward_ranges: list of (min, max) tuples
                - disliked_skills: set of skills (from not_my_skillset feedback)
            user_positive_feedback: Optional dict mapping opportunity_id -> similarity_score
                for opportunities similar to ones user liked
            viewed_opportunity_similarity: Optional dict mapping opportunity_id -> similarity_score
                for opportunities similar to ones user has viewed
            
        Returns:
            Sorted list of opportunities with highest relevance first
        """
        if not opportunities:
            logger.debug("No opportunities to rank")
            return opportunities
        
        if not user_skills:
            logger.warning("No user skills provided, returning unranked opportunities")
            return opportunities
        
        logger.info(f"Ranking {len(opportunities)} opportunities for user with {len(user_skills)} skills")
        
        # Normalize user skills for comparison
        user_skills_normalized = [skill.lower().strip() for skill in user_skills]
        
        # Calculate reward statistics for normalization
        reward_stats = self._calculate_reward_statistics(opportunities)
        
        # Score each opportunity
        scored_opportunities = []
        for opp in opportunities:
            try:
                score = self._calculate_relevance_score(
                    opp,
                    user_skills_normalized,
                    reward_stats,
                    user_feedback_patterns,
                    user_positive_feedback,
                    viewed_opportunity_similarity
                )
                scored_opportunities.append((opp, score))
                logger.debug(
                    f"Scored '{opp.title[:40]}...' - Total: {score:.3f} "
                    f"(Skills: {len(set(user_skills_normalized) & set([s.lower() for s in opp.key_skills]))} matches)"
                )
            except Exception as e:
                logger.warning(f"Error scoring opportunity '{opp.title}': {e}")
                # Assign neutral score on error
                scored_opportunities.append((opp, 0.5))
        
        # Sort by score (descending)
        scored_opportunities.sort(key=lambda x: x[1], reverse=True)
        
        # Log top and bottom scores for debugging
        if scored_opportunities:
            top_score = scored_opportunities[0][1]
            bottom_score = scored_opportunities[-1][1]
            logger.info(
                f"Ranking complete - Top score: {top_score:.3f} ('{scored_opportunities[0][0].title[:30]}...'), "
                f"Bottom score: {bottom_score:.3f}"
            )
        
        # Return sorted opportunities (without scores)
        return [opp for opp, _ in scored_opportunities]
    
    def _calculate_relevance_score(
        self,
        opportunity: OpportunitySchema,
        user_skills_normalized: List[str],
        reward_stats: Dict[str, float],
        user_feedback_patterns: Optional[Dict[str, any]] = None,  # type: ignore
        user_positive_feedback: Optional[Dict[str, float]] = None,  # opportunity_id -> similarity score
        viewed_opportunity_similarity: Optional[Dict[str, float]] = None  # opportunity_id -> similarity score to viewed opportunities
    ) -> float:
        """
        Calculate comprehensive relevance score for an opportunity.
        
        Returns:
            Float score between 0 and 1 (higher is more relevant)
        """
        # 1. Skill Match Score (40%)
        skill_score = self._calculate_skill_match_score(
            opportunity.key_skills,
            user_skills_normalized
        )
        
        # 2. Freshness Score (15%)
        freshness_score = self._calculate_freshness_score(opportunity.created_at)
        
        # 3. Deadline Urgency Score (15%)
        deadline_score = self._calculate_deadline_score(opportunity.deadline)
        
        # 4. Quality Signal Score (20%)
        quality_score = self._calculate_quality_score(
            opportunity.is_featured or False,
            opportunity.is_verified or False,
            opportunity.exclusive or False
        )
        
        # 5. Reward Value Score (10%)
        reward_score = self._calculate_reward_score(
            opportunity.reward_amount,
            reward_stats
        )
        
        # 6. Company Logo Score (5%)
        logo_score = self._calculate_company_logo_score(opportunity.company_logo)
        
        # 7. User Feedback Score (5%) - Boost opportunities similar to ones user liked
        feedback_score = self._calculate_user_feedback_score(
            str(opportunity.id),
            opportunity,
            user_positive_feedback
        )
        
        # 8. View History Score (3%) - Boost opportunities similar to ones user has viewed
        view_score = self._calculate_view_history_score(
            str(opportunity.id),
            viewed_opportunity_similarity
        )
        
        # Weighted combination
        total_score = (
            self.WEIGHT_SKILL_MATCH * skill_score +
            self.WEIGHT_FRESHNESS * freshness_score +
            self.WEIGHT_DEADLINE * deadline_score +
            self.WEIGHT_QUALITY * quality_score +
            self.WEIGHT_REWARD * reward_score +
            self.WEIGHT_COMPANY_LOGO * logo_score +
            self.WEIGHT_USER_FEEDBACK * feedback_score +
            self.WEIGHT_VIEW_HISTORY * view_score
        )
        
        # Apply feedback penalties if user feedback patterns are provided
        if user_feedback_patterns:
            penalty_multiplier = self._apply_feedback_penalties(
                opportunity,
                user_feedback_patterns,
                user_skills_normalized
            )
            total_score *= penalty_multiplier
            logger.debug(
                f"Applied feedback penalty multiplier: {penalty_multiplier:.2f} to '{opportunity.title[:30]}...'"
            )
        
        logger.debug(
            f"Score breakdown for '{opportunity.title[:30]}...' - "
            f"Skill: {skill_score:.2f}, Fresh: {freshness_score:.2f}, "
            f"Deadline: {deadline_score:.2f}, Quality: {quality_score:.2f}, "
            f"Reward: {reward_score:.2f}, Logo: {logo_score:.2f}, "
            f"Feedback: {feedback_score:.2f}, View: {view_score:.2f}, "
            f"Total: {total_score:.3f}"
        )
        
        return total_score
    
    def _calculate_skill_match_score(
        self,
        opportunity_skills: List[str],
        user_skills_normalized: List[str]
    ) -> float:
        """
        Calculate skill match score based on overlap and coverage.
        
        Considers:
        - Number of matching skills
        - Percentage of required skills covered
        - Percentage of user skills utilized
        """
        if not opportunity_skills:
            # No skills required = baseline score
            return 0.5
        
        # Normalize opportunity skills
        opp_skills_normalized = [skill.lower().strip() for skill in opportunity_skills]
        
        # Find intersection
        matching_skills = set(user_skills_normalized) & set(opp_skills_normalized)
        num_matches = len(matching_skills)
        
        if num_matches == 0:
            # Should not happen if filtered correctly, but defensive
            return 0.1
        
        # Coverage score: What percentage of required skills does user have?
        coverage_score = num_matches / len(opp_skills_normalized)
        
        # Utilization score: What percentage of user's skills are relevant?
        utilization_score = num_matches / len(user_skills_normalized)
        
        # Bonus for multiple matches (logarithmic scaling)
        match_bonus = math.log2(num_matches + 1) / 4.0  # Max ~1.0 for 16 matches
        
        # Weighted combination (favor coverage over utilization)
        score = (
            0.6 * coverage_score +
            0.3 * utilization_score +
            0.1 * min(match_bonus, 1.0)
        )
        
        return min(score, 1.0)
    
    def _calculate_freshness_score(self, created_at: Optional[datetime]) -> float:
        """
        Calculate freshness score - newer opportunities are more relevant.
        
        Uses exponential decay with half-life of 7 days.
        """
        if not created_at:
            return 0.5  # Neutral score
        
        try:
            now = datetime.now(timezone.utc)
            
            # Ensure created_at is timezone-aware
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            
            age_days = (now - created_at).total_seconds() / 86400.0
            
            # Exponential decay with 7-day half-life
            # Score = 1.0 for new, 0.5 at 7 days, 0.25 at 14 days, etc.
            half_life_days = 7.0
            score = math.pow(0.5, age_days / half_life_days)
            
            # Clamp to [0.1, 1.0] range
            return max(0.1, min(score, 1.0))
        except Exception as e:
            logger.warning(f"Error calculating freshness score: {e}")
            return 0.5
    
    def _calculate_deadline_score(self, deadline: Optional[datetime]) -> float:
        """
        Calculate deadline urgency score.
        
        Opportunities expiring soon get higher scores (urgency).
        Those with no deadline or far future get baseline scores.
        """
        if not deadline:
            return 0.5  # Neutral score for no deadline
        
        try:
            now = datetime.now(timezone.utc)
            
            # Ensure deadline is timezone-aware
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=timezone.utc)
            
            days_until_deadline = (deadline - now).total_seconds() / 86400.0
            
            if days_until_deadline < 0:
                # Already expired (shouldn't happen in production)
                return 0.0
            
            # Scoring curve:
            # - 1-3 days: Very high urgency (0.9-1.0)
            # - 4-7 days: High urgency (0.7-0.9)
            # - 8-14 days: Medium urgency (0.5-0.7)
            # - 15-30 days: Low urgency (0.3-0.5)
            # - 30+ days: Baseline (0.3)
            
            if days_until_deadline <= 3:
                score = 0.9 + (3 - days_until_deadline) / 30.0
            elif days_until_deadline <= 7:
                score = 0.7 + (7 - days_until_deadline) / 20.0
            elif days_until_deadline <= 14:
                score = 0.5 + (14 - days_until_deadline) / 35.0
            elif days_until_deadline <= 30:
                score = 0.3 + (30 - days_until_deadline) / 80.0
            else:
                score = 0.3
            
            return max(0.1, min(score, 1.0))
        except Exception as e:
            logger.warning(f"Error calculating deadline score: {e}")
            return 0.5
    
    def _calculate_quality_score(
        self,
        is_featured: bool,
        is_verified: bool,
        is_exclusive: bool
    ) -> float:
        """
        Calculate quality signal score based on opportunity attributes.
        
        Featured, verified, and exclusive opportunities are higher quality.
        """
        base_score = 0.5  # Baseline for standard opportunities
        
        # Apply multiplicative boosts
        multiplier = 1.0
        if is_featured:
            multiplier *= self.BOOST_FEATURED
        if is_verified:
            multiplier *= self.BOOST_VERIFIED
        if is_exclusive:
            multiplier *= self.BOOST_EXCLUSIVE
        
        score = base_score * multiplier
        
        # Normalize to [0.5, 1.0] range
        # Standard opp: 0.5, All signals: ~1.0
        return min(score, 1.0)
    
    def _calculate_reward_score(
        self,
        reward_amount: Optional[float],
        reward_stats: Dict[str, float]
    ) -> float:
        """
        Calculate reward value score using statistical normalization.
        
        Higher rewards get higher scores, but using logarithmic scaling
        to prevent extreme values from dominating.
        """
        if not reward_amount or reward_amount <= 0:
            return 0.3  # Low score for no/zero reward
        
        try:
            mean = reward_stats['mean']
            std = reward_stats['std']
            
            if std == 0:
                # All rewards are the same
                return 0.5
            
            # Z-score normalization with logarithmic scaling
            log_amount = math.log(reward_amount + 1)
            log_mean = math.log(mean + 1)
            log_std = math.log(std + 1) if std > 1 else 1.0
            
            z_score = (log_amount - log_mean) / log_std
            
            # Convert z-score to 0-1 range using sigmoid
            # z=0 (mean) -> 0.5, z=2 (high) -> ~0.88, z=-2 (low) -> ~0.12
            score = 1.0 / (1.0 + math.exp(-z_score))
            
            return max(0.1, min(score, 1.0))
        except Exception as e:
            logger.warning(f"Error calculating reward score: {e}")
            return 0.5
    
    def _calculate_company_logo_score(self, company_logo: Optional[str]) -> float:
        """
        Calculate company logo score.
        
        Opportunities with company logos get a boost as they indicate
        more professional/complete listings.
        
        Args:
            company_logo: Company logo URL or None
            
        Returns:
            Score: 1.0 if logo exists, 0.0 if not
        """
        if company_logo and company_logo.strip():
            # Logo exists and is not empty
            return 1.0
        else:
            # No logo - neutral/low score
            return 0.0
    
    def _apply_feedback_penalties(
        self,
        opportunity: OpportunitySchema,
        user_feedback_patterns: Dict[str, any],  # type: ignore
        user_skills_normalized: List[str]
    ) -> float:
        """
        Apply feedback-based penalties to opportunity score.
        
        Hard negatives (multiply by 0.1-0.3):
        - Disliked opportunity type
        - Disliked platform/source
        - Disliked reward range
        
        Soft negatives (multiply by 0.5-0.7):
        - Skills overlap with disliked opportunities (not_my_skillset)
        
        Args:
            opportunity: The opportunity being scored
            user_feedback_patterns: Dict with dislike patterns
            user_skills_normalized: User's normalized skills
            
        Returns:
            Multiplier between 0.0 and 1.0 (1.0 = no penalty)
        """
        multiplier = 1.0
        
        # Hard negative: Disliked opportunity type
        disliked_types = user_feedback_patterns.get('disliked_types', set())
        if opportunity.opportunity_type in disliked_types:
            logger.debug(f"Hard penalty: disliked type '{opportunity.opportunity_type}'")
            multiplier *= 0.2  # Strong penalty
        
        # Hard negative: Disliked platform/source
        disliked_platforms = user_feedback_patterns.get('disliked_platforms', set())
        if opportunity.platform_name in disliked_platforms:
            logger.debug(f"Hard penalty: disliked platform '{opportunity.platform_name}'")
            multiplier *= 0.2  # Strong penalty
        
        # Hard negative: Disliked reward range
        disliked_reward_ranges = user_feedback_patterns.get('disliked_reward_ranges', [])
        if opportunity.reward_amount:
            for min_reward, max_reward in disliked_reward_ranges:
                if min_reward <= opportunity.reward_amount <= max_reward:
                    logger.debug(f"Hard penalty: reward {opportunity.reward_amount} in disliked range [{min_reward}, {max_reward}]")
                    multiplier *= 0.25  # Strong penalty
                    break
        
        # Soft negative: Skills overlap with disliked opportunities
        disliked_skills = user_feedback_patterns.get('disliked_skills', set())
        if disliked_skills:
            opp_skills_normalized = [skill.lower().strip() for skill in opportunity.key_skills]
            overlap = set(opp_skills_normalized) & disliked_skills
            if overlap:
                # More overlap = stronger penalty, but still soft
                overlap_ratio = len(overlap) / max(len(opp_skills_normalized), 1)
                # Penalty: 0.7 for 50% overlap, 0.5 for 100% overlap
                skill_penalty = 0.7 - (overlap_ratio * 0.2)
                multiplier *= skill_penalty
                logger.debug(f"Soft penalty: {len(overlap)} disliked skills overlap, penalty: {skill_penalty:.2f}")
        
        return max(0.0, min(multiplier, 1.0))  # Clamp to [0.0, 1.0]
    
    def _calculate_reward_statistics(
        self,
        opportunities: List[OpportunitySchema]
    ) -> Dict[str, float]:
        """
        Calculate reward statistics for normalization.
        
        Returns:
            Dict with 'mean', 'std', 'min', 'max' keys
        """
        rewards = [
            opp.reward_amount for opp in opportunities 
            if opp.reward_amount and opp.reward_amount > 0
        ]
        
        if not rewards:
            return {'mean': 0.0, 'std': 1.0, 'min': 0.0, 'max': 0.0}
        
        mean = sum(rewards) / len(rewards)
        variance = sum((r - mean) ** 2 for r in rewards) / len(rewards)
        std = math.sqrt(variance) if variance > 0 else 1.0
        
        return {
            'mean': mean,
            'std': std,
            'min': min(rewards),
            'max': max(rewards)
        }
    
    def _calculate_user_feedback_score(
        self,
        opportunity_id: str,
        opportunity: OpportunitySchema,
        user_positive_feedback: Optional[Dict[str, float]] = None
    ) -> float:
        """
        Calculate user feedback score based on similarity to opportunities user liked.
        
        Args:
            opportunity_id: Current opportunity ID
            opportunity: Current opportunity schema
            user_positive_feedback: Dict mapping opportunity_id to similarity score (0.0-1.0)
            
        Returns:
            Score between 0.0 and 1.0 (higher = more similar to liked opportunities)
        """
        if not user_positive_feedback:
            return 0.5  # Neutral score if no feedback data
        
        # Check if we have similarity scores for this opportunity
        # The similarity score should be pre-calculated based on:
        # - Skill overlap with liked opportunities
        # - Same opportunity type/platform
        # - Similar reward ranges
        
        similarity_score = user_positive_feedback.get(opportunity_id, 0.5)
        
        # Normalize to [0.0, 1.0] range
        return max(0.0, min(1.0, similarity_score))
    
    def _calculate_view_history_score(
        self,
        opportunity_id: str,
        viewed_opportunity_similarity: Optional[Dict[str, float]] = None
    ) -> float:
        """
        Calculate view history score - boost opportunities similar to ones user has viewed.
        
        Uses similarity scores to boost opportunities that are similar to viewed ones,
        enabling broader discovery of related opportunities.
        
        Args:
            opportunity_id: Current opportunity ID
            viewed_opportunity_similarity: Dict mapping opportunity_id -> similarity_score (0.0-1.0)
                Higher scores indicate more similarity to viewed opportunities
            
        Returns:
            Score: Similarity score (0.0-1.0) if available, 0.0 otherwise
        """
        if not viewed_opportunity_similarity:
            return 0.0
        
        # Return similarity score for this opportunity, or 0.0 if not found
        return viewed_opportunity_similarity.get(opportunity_id, 0.0)

