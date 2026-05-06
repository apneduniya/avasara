"""
Compact notification formatter for productized notifications.

Tight, scannable format: Title | Company on line 1, facts on line 2.
Uses opportunity.details when available. No CTA text (Telegram has Apply button).
"""

import logging
from typing import Optional, List, cast

from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from app.formatters.base import BaseOpportunityFormatter, FormatContext


logger = logging.getLogger(__name__)


class CompactFormat(BaseOpportunityFormatter):
    """Formatter for creating concise, scannable opportunity notifications."""
    
    format_id = "compact"
    supported_platforms = ["telegram", "whatsapp", "poke"]
    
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
    
    async def format(
        self,
        opportunity: OpportunitySchema,
        user: UserProfileSchema,
        matched_skills: List[str],
        skip_cache: bool = False,
        **ctx: FormatContext
    ) -> tuple[str, dict[str, str]]:
        """
        Format an opportunity into a concise, scannable notification message.
        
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

        message_parts = self._build_message_lines(opportunity, reward_str, deadline_context)

        # Build tracking parameters (get platform from context or default to first supported)
        platform: str = cast(str, ctx.get("platform")) or self.supported_platforms[0]
        format_variant: str | None = cast(str | None, ctx.get("format_variant"))
        is_ab_test: bool = cast(bool, ctx.get("is_ab_test", False))
        tracking_params = self._build_tracking_params(
            opportunity, user, matched_skills, platform, format_variant, is_ab_test
        )
        
        formatted_message = "\n".join(message_parts)
        
        if not skip_cache:
            await self._cache_message(cache_key, formatted_message, tracking_params, opportunity.id or 0)
        
        return formatted_message, tracking_params
