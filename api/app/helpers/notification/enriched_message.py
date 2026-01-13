"""
Enriched notification formatter for productized notifications.

Answers the three key questions:
- Why this opportunity? (tags, reward, skills)
- Why now? (deadline urgency)
- Why for me? (matched skills, location, opportunity type)
"""

import datetime
from typing import Optional, List

from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from shared.utils.currency import CurrencyFormatter
from infra.currency.converter import CurrencyConverter
from app.core.logging import logger
from app.utils.opportunity_link import get_custom_opportunity_link


# Mapping of opportunity types to user-friendly category names
OPPORTUNITY_TYPE_LABELS = {
    "grant": "Grant",
    "scholarship": "Scholarship",
    "freelance": "Bounty",
    "job": "Job",
    "internship": "Internship",
    "fellowship": "Fellowship",
    "hackathon": "Hackathon",
    "events": "Event",
    "other": "Opportunity"
}

# Mapping of skills to user-friendly tags
SKILL_TAGS = {
    "artificial_intelligence": "AI",
    "blockchain": "Web3",
    "ui_ux_design": "Design",
    "full_stack_development": "Full Stack",
    "data_science": "Data Science",
    "cybersecurity": "Security",
    "game_development": "Gaming",
    "technical_writing": "Writing",
    "content_creation": "Content",
    "digital_marketing": "Marketing",
    "graphic_design": "Design",
    "social_media_management": "Social Media",
    "video_editing": "Video",
    "community_manager": "Community"
}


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
    
    # Use custom opportunity link format (frontend page)
    # Frontend will handle authentication and redirect to actual link
    # Note: opportunity.slug may not be available in schema, generate from title if needed
    custom_link = get_custom_opportunity_link(
        opportunity_id=opportunity.id or 0, 
        title=opportunity.title, 
        slug=getattr(opportunity, 'slug', None) or ""
    )
    if telegram_username:
        # Add telegram_username as query param for tracking
        custom_link += f"?telegram_username={telegram_username}"
    
    message_parts.append(f"🔗 [Know More]({custom_link})")
    
    return "\n".join(message_parts)

