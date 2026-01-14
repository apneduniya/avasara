"""
Enriched notification formatter for productized notifications.

Answers the three key questions:
- Why this opportunity? (tags, reward, skills)
- Why now? (deadline urgency)
- Why for me? (matched skills, location, opportunity type)
"""

import logging
import datetime
from typing import Optional, List

from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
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


def get_deadline_urgency(deadline: datetime.datetime) -> Optional[str]:
    """Determine deadline urgency context."""
    now = datetime.datetime.now(datetime.timezone.utc)
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=datetime.timezone.utc)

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


def check_location_match(opportunity: OpportunitySchema, user: UserProfileSchema) -> bool:
    """Check if opportunity location matches user city (city is used for opportunity filtering)."""
    if not opportunity.location:
        return False

    opp_location = opportunity.location.lower().strip()

    # Check for exact match or city name match
    if opp_location == "remote":
        return True  # Remote matches everyone

    # Only check city (not country) for opportunity filtering
    user_city = (user.city or "").lower().strip() if user.city else ""

    if not user_city:
        return False

    # Simple substring match for city names
    if user_city in opp_location or opp_location in user_city:
        return True

    return False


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
) -> str:
    """
    Format an opportunity into an enriched Telegram notification.

    Answers:
    - Why this opportunity? (tags, reward range)
    - Why now? (deadline urgency)
    - Why for me? (matched skills, location, type)
    """
    # Generate cache key based on opportunity and user data
    matched_skills_sorted = sorted(matched_skills)  # Ensure consistent ordering
    cache_key = f"opp_format:{opportunity.id}:{user.id}:{user.preferred_currency}:{','.join(matched_skills_sorted)}"

    # Try to get from cache first
    try:
        redis = await get_redis_client()
        if redis:
            cached_message = await redis.get(cache_key)
            if cached_message:
                logger.debug(f"Cache hit for opportunity {opportunity.id}")
                return cached_message.decode('utf-8')
    except Exception as e:
        logger.warning(f"Cache read error: {e}")

    # Cache miss - format the message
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

    # Header: Type (Reward Range) — Tags
    header = f"*{opp_type_label}"
    if reward_str:
        header += f" ({reward_str})"
    if tags_str:
        header += f" — {tags_str}"
    header += "*"
    message_parts.append(header)
    message_parts.append(f"*{title}*")
    message_parts.append("")  # Empty line

    # Match Score and Overview
    total_skills = len(opportunity.key_skills)
    match_score = calculate_match_score(matched_skills, total_skills)

    # Add match score and skill breakdown
    match_info = f"🎯 {match_score}% Match"
    if total_skills > 0:
        matched_count = len(matched_skills)
        match_info += f" • ✅ {matched_count} of {total_skills} skills"
    message_parts.append(match_info)

    # Add contextual value highlight
    contextual_highlight = get_contextual_value_highlight(opportunity, user)
    if contextual_highlight:
        message_parts.append(contextual_highlight)

    message_parts.append("")  # Empty line

    # Why for me? - Matched skills with reasoning
    if matched_skills:
        # Calculate match strength for each skill
        total_skills = len(opportunity.key_skills)
        skill_reasoning = []
        for skill in matched_skills[:3]:
            # Count how many times this skill appears in opportunity requirements
            match_count = opportunity.key_skills.count(skill)
            match_strength = min(3, match_count)  # Max 3 stars
            stars = "★" * match_strength + "☆" * (3 - match_strength)
            skill_label = format_skill_for_display(skill)
            skill_reasoning.append(f"{stars} {skill_label}")

        message_parts.append("✨ *Why this match:*")
        for reasoning in skill_reasoning:
            message_parts.append(reasoning)
        message_parts.append("")  # Empty line

    # Why for me? - Location match
    if check_location_match(opportunity, user):
        message_parts.append(f"📍 Location match: {opportunity.location}")

    # Why for me? - Opportunity type context
    if opportunity.opportunity_type in ["grant", "scholarship"]:
        message_parts.append(f"🎯 Matches your interest in Grants & Funding")
    elif opportunity.opportunity_type == "freelance":
        message_parts.append(f"🎯 Matches your interest in Bounties & Freelance")
    elif opportunity.opportunity_type == "events":
        message_parts.append(f"🎯 Matches your interest in Events & Meetups")

    message_parts.append("")  # Empty line

    # Description
    message_parts.append(opportunity.description)
    message_parts.append("")  # Empty line

    # Why now? - Deadline urgency
    urgency = get_deadline_urgency(opportunity.deadline)
    if urgency:
        message_parts.append(f"⏰ {urgency}")

    # Additional details
    if opportunity.company_name:
        message_parts.append(f"🏢 {opportunity.company_name}")

    message_parts.append(f"🌍 {opportunity.location}")

    # Deadline (always show)
    deadline_str = opportunity.deadline.strftime("%b %d, %Y")
    message_parts.append(f"📅 Deadline: {deadline_str}")

    # Link with custom opportunity page (frontend will handle tracking)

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

    # Use custom opportunity link format with tracking parameters
    # Frontend will handle authentication and redirect to actual link
    custom_link = get_custom_opportunity_link(
        opportunity_id=opportunity.id or 0,
        title=opportunity.title,
        slug=getattr(opportunity, 'slug', None) or "",
        tracking_params=tracking_params
    )

    message_parts.append(f"🔗 [Know More]({custom_link})")

    formatted_message = "\n".join(message_parts)

    # Cache the formatted message (1 hour TTL)
    try:
        if redis:
            await redis.setex(cache_key, 3600, formatted_message)
            logger.debug(f"Cached formatted message for opportunity {opportunity.id}")
    except Exception as e:
        logger.warning(f"Cache write error: {e}")

    return formatted_message