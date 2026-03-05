"""
Base formatter for opportunity notifications.

Provides abstract base class and shared helper methods for all formatters.
"""

import logging
import json
from abc import ABC, abstractmethod
from typing import Optional, List, TypedDict, Unpack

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


class FormatContext(TypedDict, total=False):
    """Optional context for format method."""
    location_match: bool | None
    format_variant: str | None  # Format variant used (compact, rich, etc.) - for A/B testing analytics
    platform: str | None  # Platform name (telegram, whatsapp, etc.)
    is_ab_test: bool | None  # Whether this notification is part of A/B testing


class BaseOpportunityFormatter(ABC):
    """Abstract base class for opportunity notification formatters."""
    
    format_id: str
    supported_platforms: List[str]
    
    def __init__(self):
        self._currency_converter = CurrencyConverter()
    
    @abstractmethod
    async def format(
        self,
        opportunity: OpportunitySchema,
        user: UserProfileSchema,
        matched_skills: List[str],
        skip_cache: bool = False,
        **ctx: Unpack[FormatContext]
    ) -> tuple[str, dict[str, str]]:
        """
        Format an opportunity into a notification message.
        
        Args:
            opportunity: The opportunity to format
            user: The user receiving the notification
            matched_skills: List of skills that matched
            skip_cache: Whether to skip the cache
            **ctx: Optional context (location_match, format_variant, etc.)
        
        Returns:
            tuple[str, dict[str, str]]: (Formatted message, tracking parameters)
        """
        pass
    
    async def _format_reward(self, opportunity: OpportunitySchema, user_currency: str) -> Optional[str]:
        """Format reward amount in user's preferred currency.
        
        Args:
            opportunity: The opportunity to format
            user_currency: The user's preferred currency
        
        Returns:
            Optional[str]: The formatted reward amount

        Example:
            - If the reward amount is 1000 and the currency is USD, returns "$1,000"
            - If the reward amount is 1000 and the currency is INR, returns "₹10,000"
        """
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
        """Get deadline context for notification.
        
        Args:
            deadline: The deadline to format
        
        Returns:
            Optional[str]: The deadline context (formatted date string)

        Example:
            - If the deadline is today, returns "ends today"
            - If the deadline is tomorrow, returns "1 day left"
            - If the deadline is in 3 days, returns "3 days left"
            - If the deadline is in 7 days, returns "this week"
            - If the deadline is in more than 7 days, returns "Apr 1" or "Apr 1, 2026" (if different year)
        """
        now = utc_now()
        if deadline.tzinfo is None:
            deadline = ensure_utc(deadline)

        time_left = deadline - now
        if time_left.days < 0:
            return None

        if time_left.days == 0:
            return "Ends today"
        elif time_left.days == 1:
            return "1 day left"
        elif time_left.days <= 3:
            return f"{time_left.days} days left"
        elif time_left.days <= 7:
            return "This week"
        else:
            # Format far-future dates nicely: "Apr 1" or "Apr 1, 2026" if different year
            current_year = now.year
            deadline_year = deadline.year
            
            if deadline_year == current_year:
                return deadline.strftime("%b %d")  # "Apr 1"
            else:
                return deadline.strftime("%b %d, %Y")  # "Apr 1, 2026"
    
    def _calculate_match_score(self, matched_skills: List[str], total_skills: int) -> int:
        """Calculate match score as percentage.
        
        Args:
            matched_skills: List of skills that matched
            total_skills: Total number of skills
        
        Returns:
            int: The match score

        Example:
            - If the matched skills are 3 and the total skills are 10, returns 30
            - If the matched skills are 5 and the total skills are 10, returns 50
        """
        if total_skills == 0:
            return 0
        return min(100, int((len(matched_skills) / total_skills) * 100))

    def _get_details_snippet(self, opportunity: OpportunitySchema) -> Optional[str]:
        """Extract a short snippet from opportunity.details when available.

        Args:
            opportunity: The opportunity to extract the details from
        
        Returns:
            Optional[str]: The details snippet

        Example:
            - If the details are "Full-time, 40 hours/week", returns "Full-time"
            - If the details are "Part-time, 20 hours/week", returns "Part-time"
            - If the details are "Contract, 30 hours/week", returns "Contract"
            - If the details are "Internship, 10 hours/week", returns "Internship"
            - If the details are "Fellowship, 20 hours/week", returns "Fellowship"
            - If the details are "Hackathon, 10 hours/week", returns "Hackathon"
            - If the details are "Event, 10 hours/week", returns "Event"
            - If the details are "Other, 10 hours/week", returns "Other"
        """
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
    
    def _build_tracking_params(
        self,
        opportunity: OpportunitySchema,
        user: UserProfileSchema,
        matched_skills: List[str],
        platform: str,
        format_variant: str | None = None,
        is_ab_test: bool = False
    ) -> dict[str, str]:
        """
        Build tracking parameters for analytics.
        
        Platform-agnostic base implementation. Subclasses can override for platform-specific tracking.
        
        Args:
            opportunity: The opportunity being tracked
            user: The user receiving the notification
            matched_skills: List of matched skills
            platform: Platform name (telegram, whatsapp, etc.)
            format_variant: Format variant used (compact, rich, etc.) - for A/B testing analytics
            is_ab_test: Whether this notification was part of A/B testing
        
        Returns:
            dict[str, str]: Tracking parameters for analytics
        """
        tracking_params = {
            "utm_source": platform,
            "utm_medium": "notification",
            "utm_campaign": "skill_match",
            "opportunity_id": str(opportunity.id or 0),
            "match_score": str(self._calculate_match_score(matched_skills, len(opportunity.key_skills))),
            "format_id": self.format_id,  # Track which format was used
        }
        
        # A/B testing tracking
        if format_variant:
            tracking_params["format_variant"] = format_variant
        if is_ab_test:
            tracking_params["ab_test"] = "true"
            tracking_params["ab_variant"] = self.format_id  # Track which variant in A/B test
        
        # Platform-specific identifier (subclasses can override to add more)
        if platform == "telegram" and user.opportunity_delivery_channel:
            telegram_username = getattr(user.opportunity_delivery_channel, 'telegram_username', None)
            if telegram_username:
                tracking_params["telegram_username"] = telegram_username
        elif platform == "whatsapp" and user.opportunity_delivery_channel:
            whatsapp_phone = getattr(user.opportunity_delivery_channel, 'whatsapp_phone_number', None)
            if whatsapp_phone:
                tracking_params["whatsapp_phone"] = whatsapp_phone
        
        return tracking_params
    
    def _build_cache_key(
        self,
        opportunity: OpportunitySchema,
        user: UserProfileSchema,
        matched_skills: List[str],
    ) -> str:
        """Build cache key for the opportunity."""
        matched_skills_sorted = sorted(matched_skills)
        return f"opp_format:{self.format_id}:{opportunity.id or 0}:{user.id or 0}:{user.preferred_currency or 'USD'}:{','.join(matched_skills_sorted)}"
    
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

    async def _invalidate_cache(self, cache_key: str) -> None:
        """Invalidate cached message for this key."""
        try:
            redis = await get_redis_client()
            if redis:
                await redis.delete(cache_key)
                logger.debug(f"Invalidated cache for key {cache_key[:60]}...")
        except Exception as e:
            logger.warning(f"Cache invalidation error: {e}")
