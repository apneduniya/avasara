"""
Enriched notification formatter for productized notifications.

Tight, scannable format: Title | Company on line 1, facts on line 2.
Uses opportunity.details when available. No CTA text (Telegram has Apply button).
"""

import logging
import json
from typing import Optional, List

from shared.schemas.opportunity import (
    OpportunitySchema,
    JobDetails,
    InternshipDetails,
    FreelanceDetails,
    HackathonDetails,
    FellowshipDetails,
    EventDetails,
)
from shared.schemas.users_profile import UserProfileSchema
from shared.constants.timestamp import UTCDateTime, utc_now, ensure_utc
from shared.utils.currency import CurrencyFormatter
from infra.currency.converter import CurrencyConverter
from infra.redis_client import get_redis_client


logger = logging.getLogger(__name__)


class EnrichedOpportunityFormatter:
    """Formatter for creating concise, personal opportunity notifications."""
    
    def __init__(self):
        self._currency_converter = CurrencyConverter()
    
    
    async def _format_reward(self, opportunity: OpportunitySchema, user_currency: str) -> Optional[str]:
        """Format reward amount in user's preferred currency."""
        if not opportunity.reward_amount or not opportunity.currency:
            return None
        
        try:
            converted_amount = await self._currency_converter.convert(
                opportunity.reward_amount,
                opportunity.currency,
                user_currency
            )
            return CurrencyFormatter.format_amount(converted_amount, user_currency)
        except Exception as e:
            logger.warning(f"Failed to format reward: {e}")
            return CurrencyFormatter.format_amount(opportunity.reward_amount, opportunity.currency)
    
    def _get_deadline_context(self, deadline: UTCDateTime) -> Optional[str]:
        """Get deadline context for notification."""
        now = utc_now()
        if deadline.tzinfo is None:
            deadline = ensure_utc(deadline)

        time_left = deadline - now
        if time_left.days < 0:
            return None

        if time_left.days == 0:
            return "ends today"
        elif time_left.days == 1:
            return "1 day left"
        elif time_left.days <= 3:
            return f"{time_left.days} days left"
        elif time_left.days <= 7:
            return "this week"

        return None
    
    def _calculate_match_score(self, matched_skills: List[str], total_skills: int) -> int:
        """Calculate match score as percentage."""
        if total_skills == 0:
            return 0
        return min(100, int((len(matched_skills) / total_skills) * 100))

    def _get_details_snippet(self, opportunity: OpportunitySchema) -> Optional[str]:
        """Extract a short snippet from opportunity.details when available."""
        details = opportunity.details
        if not details:
            return None

        # Employment type (Job): full-time, part-time, contract
        if isinstance(details, JobDetails) and details.employment_type:
            return details.employment_type.replace("-", " ")

        # Timeline (Freelance)
        if isinstance(details, FreelanceDetails) and details.timeline:
            return details.timeline

        # Duration (Internship, Fellowship)
        if isinstance(details, InternshipDetails) and details.duration:
            return details.duration
        if isinstance(details, FellowshipDetails) and details.duration:
            return details.duration

        # Team size (Hackathon)
        if isinstance(details, HackathonDetails) and details.team_size:
            return details.team_size

        # Event format
        if isinstance(details, EventDetails) and details.event_format:
            return details.event_format

        return None

    def _build_message_lines(
        self,
        opportunity: OpportunitySchema,
        reward_str: Optional[str],
        deadline_context: Optional[str],
    ) -> List[str]:
        """Build notification lines: Line 1 = Title | Company, Line 2 = facts."""
        title = opportunity.title
        company = opportunity.company_name
        location = opportunity.location
        details_snippet = self._get_details_snippet(opportunity)

        # Line 1: Title | Company
        line1_parts = [f"*{title}*"]
        if company:
            line1_parts.append(f"| {company}")
        line1 = " ".join(line1_parts)

        # Line 2: Reward · Details · Location · Deadline (only when we have data)
        line2_parts = []
        if reward_str:
            line2_parts.append(reward_str)
        if details_snippet:
            line2_parts.append(details_snippet)
        if location and location.lower() != "remote":
            line2_parts.append(location)
        if deadline_context:
            line2_parts.append(deadline_context)

        lines = [line1]
        if line2_parts:
            lines.append(" · ".join(line2_parts))

        return lines
    
    def _build_tracking_params(
        self,
        opportunity: OpportunitySchema,
        user: UserProfileSchema,
        matched_skills: List[str]
    ) -> dict[str, str]:
        """Build tracking parameters for analytics."""
        tracking_params = {
            "utm_source": "telegram",
            "utm_medium": "notification",
            "utm_campaign": "skill_match",
            "opportunity_id": str(opportunity.id or 0),
            "match_score": str(self._calculate_match_score(matched_skills, len(opportunity.key_skills)))
        }
        
        if user.opportunity_delivery_channel and hasattr(user.opportunity_delivery_channel, 'telegram_username'):
            telegram_username = user.opportunity_delivery_channel.telegram_username
            if telegram_username:
                tracking_params["telegram_username"] = telegram_username
        
        return tracking_params
    
    async def _get_cached_message(
        self,
        cache_key: str,
        opportunity_id: int
    ) -> Optional[tuple[str, dict[str, str]]]:
        """Try to get cached formatted message."""
        try:
            redis = await get_redis_client()
            if redis:
                cached_data = await redis.get(cache_key)
                if cached_data:
                    try:
                        data = json.loads(cached_data.decode('utf-8'))
                        if isinstance(data, dict) and "message" in data and "tracking_params" in data:
                            logger.debug(f"Cache hit for opportunity {opportunity_id}")
                            return data["message"], data["tracking_params"]
                    except json.JSONDecodeError:
                        logger.debug(f"Old cache format for opportunity {opportunity_id}")
                        pass
        except Exception as e:
            logger.warning(f"Cache read error: {e}")
        
        return None
    
    async def _cache_message(
        self,
        cache_key: str,
        message: str,
        tracking_params: dict[str, str],
        opportunity_id: int
    ) -> None:
        """Cache the formatted message."""
        try:
            redis = await get_redis_client()
            if redis:
                cache_data = {
                    "message": message,
                    "tracking_params": tracking_params
                }
                await redis.setex(cache_key, 3600, json.dumps(cache_data))
                logger.debug(f"Cached formatted message for opportunity {opportunity_id}")
        except Exception as e:
            logger.warning(f"Cache write error: {e}")
    
    async def format(
        self,
        opportunity: OpportunitySchema,
        user: UserProfileSchema,
        matched_skills: List[str]
    ) -> tuple[str, dict[str, str]]:
        """
        Format an opportunity into a concise, personal notification message.
        
        Returns:
            tuple[str, dict[str, str]]: (Formatted message, tracking parameters)
        """
        # Check cache
        matched_skills_sorted = sorted(matched_skills)
        cache_key = f"opp_format:{opportunity.id}:{user.id}:{user.preferred_currency}:{','.join(matched_skills_sorted)}"
        
        cached_result = await self._get_cached_message(cache_key, opportunity.id or 0)
        if cached_result:
            return cached_result
        
        # Format message
        reward_str = await self._format_reward(opportunity, user.preferred_currency or "USD")
        deadline_context = self._get_deadline_context(opportunity.deadline) if opportunity.deadline else None

        message_parts = self._build_message_lines(opportunity, reward_str, deadline_context)

        # Build tracking parameters
        tracking_params = self._build_tracking_params(opportunity, user, matched_skills)
        
        formatted_message = "\n".join(message_parts)
        
        # Cache the result
        await self._cache_message(cache_key, formatted_message, tracking_params, opportunity.id or 0)
        
        return formatted_message, tracking_params

