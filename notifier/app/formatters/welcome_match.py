"""
Welcome match formatter - High-signal, founder-focused sequence.
"""

from typing import List, Optional
from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from shared.utils.opportunity_link import get_custom_opportunity_link

class WelcomeMatchFormatter:
    """Formats a sequence of messages for a new channel connection."""

    @staticmethod
    def get_welcome_sequence(
        user: UserProfileSchema,
        opportunities: List[OpportunitySchema],
        channel_type: str = "Telegram",
        is_first_connection: bool = False
    ) -> List[str]:
        """Generate a sequence of messages for the welcome flow."""
        messages = []

        # Normalize channel type for display
        display_channel = channel_type.capitalize()

        # 1. Confirmation (Always)
        messages.append(
            f"✅ *Connection Successful*\n\n"
            f"Hey {user.full_name or 'there'}! Your {display_channel} is now connected to Avasara. "
            f"I'll notify you here as soon as I find opportunities that match your profile."
        )

        # 2. Intro & Matches (Only if first connection)
        if is_first_connection and opportunities:
            messages.append(
                "I've already been scouting. 🔍 Found 3 opportunities that actually match your profile. "
                "Take a look:"
            )

            for opp in opportunities[:3]:
                # Simple match score logic (re-using _relevance_score if available)
                score = int(getattr(opp, '_relevance_score', 0.85) * 100)
                
                # Contextual highlight
                highlight = "💰 High Reward" if (opp.reward_amount or 0) > 5000 else "⚡️ Direct Match"
                
                # Find a relevant skill for the "Why"
                matched_skill = "relevant"
                if user.key_skills and opp.key_skills:
                    common = set(user.key_skills) & set(opp.key_skills)
                    if common:
                        matched_skill = list(common)[0].replace('_', ' ')

                # Build tracking parameters for analytics
                tracking_params = {
                    "utm_source": "telegram",
                    "utm_medium": "notification",
                    "utm_campaign": "welcome_match",
                    "opportunity_id": str(opp.id or 0),
                    "match_score": str(score)
                }
                if user.opportunity_delivery_channel and user.opportunity_delivery_channel.telegram_username:
                    tracking_params["telegram_username"] = user.opportunity_delivery_channel.telegram_username

                opp_msg = (
                    f"*{opp.title}* @ {opp.company_name or 'Network'}\n"
                    f"🎯 {score}% Match | {highlight}\n"
                    f"🔍 Matches your {matched_skill} stack.\n"
                    f"→ [View Details]({get_custom_opportunity_link(opportunity_id=opp.id, title=opp.title, slug=opp.slug, tracking_params=tracking_params)})"
                )
                messages.append(opp_msg)

            # 3. Outro (Only if matches sent)
            messages.append(
                "I'm back to work. I'll only ping you when I find a perfect opportunity for you 🫡"
            )

        return messages
