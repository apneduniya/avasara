"""
Rich notification formatter for productized notifications.

Enhanced format with emojis, match score, description snippet, and location context.
"""

import logging
from typing import Optional, List, cast

from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from app.formatters.base import BaseOpportunityFormatter, FormatContext


logger = logging.getLogger(__name__)


class RichFormat(BaseOpportunityFormatter):
    """Formatter for creating rich, detailed opportunity notifications."""
    
    format_id = "rich"
    supported_platforms = ["telegram"]
    
    def _truncate_description(self, description: str, max_length: int = 150) -> str:
        """Truncate description to max_length, breaking at word boundary."""
        if len(description) <= max_length:
            return description
        
        truncated = description[:max_length].rsplit(' ', 1)[0]
        return f"{truncated}..."
    
    def _is_urgent_deadline(self, deadline_context: Optional[str]) -> bool:
        """Check if deadline is urgent (within 7 days)."""
        if not deadline_context:
            return False
        urgent_patterns = ["Ends today", "1 day left", "This week"]
        return any(pattern in deadline_context for pattern in urgent_patterns)
    
    def _build_message_lines(
        self,
        opportunity: OpportunitySchema,
        reward_str: Optional[str],
        deadline_context: Optional[str],
        match_score: int,
        location_match: Optional[bool],
    ) -> List[str]:
        """Build notification lines with rich formatting."""
        title = opportunity.title
        company = opportunity.company_name
        location = opportunity.location
        
        lines = []
        
        # Line 1: Title @ Company (bold, modern spacing)
        line1_parts = [f"*{title}*"]
        if company:
            line1_parts.append(f"@ {company}")
        lines.append(" ".join(line1_parts))
        
        # Line 2: Match % · Reward · Location · Deadline (only urgent deadlines)
        line2_parts = []
        line2_parts.append(f"🎯 {match_score}% match")
        if reward_str:
            line2_parts.append(f"💰 {reward_str}")
        
        # Location with emoji
        if location_match is True:
            line2_parts.append("📍 Local")
        elif location and location.lower() != "remote":
            line2_parts.append(f"📍 {location}")
        elif location and location.lower() == "remote":
            line2_parts.append("🌍 Remote")
        
        # Only show deadline in line 2 if it's urgent (within 7 days)
        is_urgent = self._is_urgent_deadline(deadline_context)
        if is_urgent and deadline_context:
            line2_parts.append(f"📅 {deadline_context}")
        
        if line2_parts:
            lines.append("  · ".join(line2_parts))
        
        # Line 3: Description snippet
        if opportunity.description:
            description_snippet = self._truncate_description(opportunity.description, max_length=200)
            lines.append(description_snippet)
        
        # Line 4: Footer (deadline for far-future dates, location if not shown above)
        footer_parts = []
        
        # Show deadline in footer only if it's NOT urgent (far-future dates)
        if opportunity.deadline and not self._is_urgent_deadline(deadline_context):
            from shared.constants.timestamp import utc_now, ensure_utc
            deadline = ensure_utc(opportunity.deadline) if opportunity.deadline.tzinfo is None else opportunity.deadline
            current_year = utc_now().year
            deadline_year = deadline.year
            
            if deadline_year == current_year:
                deadline_str = deadline.strftime("%b %d")
            else:
                deadline_str = deadline.strftime("%b %d, %Y")
            footer_parts.append(f"📅 {deadline_str}")
        
        # Location in footer only if not already shown in line 2
        location_shown = any("Remote" in part or "Local" in part or "📍" in part for part in line2_parts)
        if not location_shown and location:
            if location.lower() == "remote":
                footer_parts.append("🌍 Remote")
            elif location_match is True:
                footer_parts.append("📍 Local")
            elif location and location.lower() != "remote":
                footer_parts.append(f"📍 {location}")
        
        if footer_parts:
            lines.append(" • ".join(footer_parts))
        
        return lines
    
    async def format(
        self,
        opportunity: OpportunitySchema,
        user: UserProfileSchema,
        matched_skills: List[str],
        skip_cache: bool = False,
        **ctx: FormatContext
    ) -> tuple[str, dict[str, str]]:
        """
        Format an opportunity into a rich, detailed notification message.
        
        Returns:
            tuple[str, dict[str, str]]: (Formatted message, tracking parameters)
        """
        cache_key = self._build_cache_key(opportunity, user, matched_skills)
        
        if skip_cache:
            await self._invalidate_cache(cache_key)
        else:
            cached_result = await self._get_cached_message(cache_key, opportunity.id or 0)
            if cached_result:
                return cached_result
        
        # Format message
        reward_str = await self._format_reward(opportunity, user.preferred_currency or "USD")
        deadline_context = self._get_deadline_context(opportunity.deadline) if opportunity.deadline else None
        match_score = self._calculate_match_score(matched_skills, len(opportunity.key_skills))
        location_match: bool | None = cast(bool | None, ctx.get("location_match"))
        
        message_parts = self._build_message_lines(
            opportunity,
            reward_str,
            deadline_context,
            match_score,
            location_match
        )

        # Build tracking parameters (get platform from context or default to first supported)
        platform: str = cast(str, ctx.get("platform")) or self.supported_platforms[0]
        format_variant: str | None = cast(str | None, ctx.get("format_variant"))
        is_ab_test: bool = cast(bool, ctx.get("is_ab_test", False))
        tracking_params = self._build_tracking_params(
            opportunity, user, matched_skills, platform, format_variant, is_ab_test
        )
        
        # Use double newlines for visible spacing in Telegram
        formatted_message = "\n\n".join(message_parts)
        
        if not skip_cache:
            await self._cache_message(cache_key, formatted_message, tracking_params, opportunity.id or 0)
        
        return formatted_message, tracking_params
