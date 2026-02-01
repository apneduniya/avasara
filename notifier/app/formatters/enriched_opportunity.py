"""
Enriched notification formatter for productized notifications.

Answers the three key questions:
- Why this opportunity? (tags, reward, skills)
- Why now? (deadline urgency)
- Why for me? (matched skills, location, opportunity type)
"""

import logging
import json
from typing import Optional, List

from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from shared.constants.timestamp import UTCDateTime, utc_now, ensure_utc
from shared.utils.currency import CurrencyFormatter
from shared.utils.opportunity_link import get_custom_opportunity_link
from shared.constants import OPPORTUNITY_TYPE_LABELS, SKILL_TAGS
from infra.currency.converter import CurrencyConverter
from infra.redis_client import get_redis_client

logger = logging.getLogger(__name__)



def format_skill_for_display(skill: str) -> str:
    """Convert skill slug to user-friendly display name."""
    # Convert snake_case to Title Case
    return skill.replace("_", " ").title()


def get_opportunity_tags(opportunity: OpportunitySchema) -> List[str]:
    """Extract relevant tags from opportunity skills."""
    tags = []
    for skill in opportunity.key_skills:
        tag = SKILL_TAGS.get(skill, format_skill_for_display(skill))
        if tag not in tags:
            tags.append(tag)
    return tags[:3]  # Limit to top 3 tags


async def format_reward_range(opportunity: OpportunitySchema, user_currency: str) -> Optional[str]:
    """Format reward amount as a range or single value in user's preferred currency."""
    if not opportunity.reward_amount or not opportunity.currency:
        return None

    try:
        converter = CurrencyConverter()

        # Convert to user's preferred currency
        converted_amount = await converter.convert(
            opportunity.reward_amount,
            opportunity.currency,
            user_currency
        )

        # Format the amount
        formatted = CurrencyFormatter.format_amount(converted_amount, user_currency)

        # For grants, often show as range (we'll use a simple heuristic)
        # If it's a grant and amount is significant, show as range
        if opportunity.opportunity_type == "grant" and converted_amount > 10000:
            # Estimate range (e.g., 10L could be 10-50L)
            min_est = converted_amount
            max_est = converted_amount * 5
            return f"{CurrencyFormatter.format_amount(min_est, user_currency)}–{CurrencyFormatter.format_amount(max_est, user_currency)}"

        return formatted
    except Exception as e:
        logger.warning(f"Failed to format reward for notification: {e}")
        # Fallback to original format
        return CurrencyFormatter.format_amount(opportunity.reward_amount, opportunity.currency)


def get_deadline_urgency(deadline: UTCDateTime) -> Optional[str]:
    """Determine deadline urgency context."""
    now = utc_now()
    if deadline.tzinfo is None:
        deadline = ensure_utc(deadline)

    time_left = deadline - now

    if time_left.days < 0:
        return None  # Already expired

    if time_left.days == 0:
        return "Deadline today"
    elif time_left.days <= 3:
        return f"Deadline in {time_left.days} days"
    elif time_left.days <= 7:
        return "Deadline this week"
    elif time_left.days <= 30:
        return "Deadline this month"

    return None  # Not urgent enough to mention


from notifier.app.service.location_matcher import NotifierLocationMatcher


def check_location_match(opportunity: OpportunitySchema, user: UserProfileSchema) -> bool:
    """Check if opportunity location matches user based on travel patterns."""
    return NotifierLocationMatcher.check_location_match(
        user_city=user.city or "",
        user_country=user.country or "",
        opp_location=opportunity.location or "",
        opp_type=opportunity.opportunity_type or "",
        is_big=opportunity.is_big or False
    )


def get_opportunity_category_label(opportunity_type: str) -> str:
    """Get user-friendly label for opportunity type."""
    return OPPORTUNITY_TYPE_LABELS.get(opportunity_type, "Opportunity")


def calculate_match_score(matched_skills: List[str], total_skills: int) -> int:
    """Calculate match score as percentage."""
    if total_skills == 0:
        return 0
    return min(100, int((len(matched_skills) / total_skills) * 100))


def get_contextual_value_highlight(opportunity: OpportunitySchema, user: UserProfileSchema) -> str | None:
    """Get a contextual value highlight based on opportunity characteristics."""
    # High reward (top 10% of opportunities)
    if opportunity.reward_amount and opportunity.reward_amount > 5000:
        return "💰 High Reward"

    # Urgent deadline (less than 3 days)
    deadline = opportunity.deadline
    from datetime import datetime as dt, timezone

    if isinstance(deadline, str):
        deadline_str: str = deadline  # Type hint for clarity
        replaced_str = str.replace(deadline_str, "Z", "+00:00")
        deadline = dt.fromisoformat(replaced_str)

    now = dt.now(timezone.utc)
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)

    time_left = deadline - now
    if time_left.days < 3 and time_left.days >= 0:
        return "⏰ Closing Soon"

    # Location match
    if check_location_match(opportunity, user):
        return "📍 Local Opportunity"

    return None


async def format_enriched_opportunity(
    opportunity: OpportunitySchema,
    user: UserProfileSchema,
    matched_skills: List[str]
) -> tuple[str, dict[str, str]]:
    """
    Format an opportunity into an enriched Telegram notification.

    Returns:
        tuple[str, dict[str, str]]: (Formatted message, tracking parameters)
    """
    # Generate cache key based on opportunity and user data
    matched_skills_sorted = sorted(matched_skills)  # Ensure consistent ordering
    cache_key = f"opp_format:{opportunity.id}:{user.id}:{user.preferred_currency}:{','.join(matched_skills_sorted)}"

    # Try to get from cache first
    try:
        redis = await get_redis_client()
        if redis:
            cached_data = await redis.get(cache_key)
            if cached_data:
                try:
                    data = json.loads(cached_data.decode('utf-8'))
                    if isinstance(data, dict) and "message" in data and "tracking_params" in data:
                        logger.debug(f"Cache hit for opportunity {opportunity.id}")
                        return data["message"], data["tracking_params"]
                except json.JSONDecodeError:
                    # Fallback for old cache format
                    logger.debug(f"Old cache format for opportunity {opportunity.id}")
                    pass
    except Exception as e:
        logger.warning(f"Cache read error: {e}")

    # Cache miss - format the message
    # ... rest of the logic ...
    # Header with opportunity type and title
    opp_type_label = get_opportunity_category_label(opportunity.opportunity_type)
    title = opportunity.title

    # Build reward range if available
    reward_str = await format_reward_range(opportunity, user.preferred_currency or "USD")

    # Get tags from skills
    tags = get_opportunity_tags(opportunity)
    tags_str = " + ".join(tags) if tags else ""

    # Start building message
    message_parts = []

    # Header: Title @ Company
    title_line = f"*{title}*"
    if opportunity.company_name:
        title_line += f" @ {opportunity.company_name}"
    message_parts.append(title_line)

    # Reward and Match Score line
    highlights = []
    highlights.append(f"🎯 {calculate_match_score(matched_skills, len(opportunity.key_skills))}% match")
    if reward_str:
        highlights.append(f"💰 {reward_str}")
    
    contextual_highlight = get_contextual_value_highlight(opportunity, user)
    if contextual_highlight:
        highlights.append(contextual_highlight)
    
    message_parts.append(" | ".join(highlights))
    message_parts.append("")  # Empty line

    # Why for me? - Scout's Note
    if matched_skills:
        skills_list = ", ".join([format_skill_for_display(s) for s in matched_skills[:3]])
        message_parts.append(f"🔍 *Scout's Note:* I found a strong fit for your {skills_list} stack.")
        message_parts.append("")  # Empty line

    # Description (Truncated for quick reading)
    desc = opportunity.description
    if len(desc) > 200:
        desc = desc[:197].strip() + "..."
    message_parts.append(desc)
    message_parts.append("")  # Empty line

    # Footer details
    footer_parts = []
    
    # Deadline urgency
    urgency = get_deadline_urgency(opportunity.deadline)
    if urgency:
        footer_parts.append(f"⏰ {urgency}")
    else:
        deadline_str = opportunity.deadline.strftime("%b %d")
        footer_parts.append(f"📅 Deadline: {deadline_str}")

    if opportunity.location:
        loc = opportunity.location
        loc_str = f"{loc[0].upper()}{loc[1:]}" if len(loc) > 1 else loc.upper()
        footer_parts.append(f"🌍 {loc_str}")

    if footer_parts:
        message_parts.append(" • ".join(footer_parts))

    telegram_username = None
    if user.opportunity_delivery_channel and hasattr(user.opportunity_delivery_channel, 'telegram_username'):
        telegram_username = user.opportunity_delivery_channel.telegram_username

    # Build tracking parameters for analytics
    tracking_params = {
        "utm_source": "telegram",
        "utm_medium": "notification",
        "utm_campaign": "skill_match",
        "opportunity_id": str(opportunity.id or 0),
        "match_score": str(calculate_match_score(matched_skills, len(opportunity.key_skills)))
    }

    if telegram_username:
        tracking_params["telegram_username"] = telegram_username

    formatted_message = "\n".join(message_parts)

    # Cache the formatted message and tracking params (1 hour TTL)
    try:
        if redis:
            cache_data = {
                "message": formatted_message,
                "tracking_params": tracking_params
            }
            await redis.setex(cache_key, 3600, json.dumps(cache_data))
            logger.debug(f"Cached formatted message and tracking for opportunity {opportunity.id}")
    except Exception as e:
        logger.warning(f"Cache write error: {e}")

    return formatted_message, tracking_params