"""
Onboarding message suites for new users.

These message suites guide users through their first interaction with Avasara,
setting expectations and explaining value.
"""

from shared.messages.types import Message, MessageSuite, UserStage, Platform


FIRST_TOUCH_CONNECTION_SUITE = MessageSuite(
    suite_id="first_touch_connection",
    stage=UserStage.FIRST_TOUCH,
    platform=Platform.TELEGRAM,
    messages=[
        Message(
            content="✅ *Telegram connected*\n\nYou'll now receive relevant opportunities here.",
            delay_seconds=0.0
        ),
        Message(
            content=(
                "What we'll send you 👇\n\n"
                "• Opportunities matched to your skills\n"
                "• Bounties, grants, jobs, hackathons\n"
                "• No spam — only when it's relevant"
            ),
            delay_seconds=2.0
        ),
        Message(
            content=(
                "📌 *What to expect*\n\n"
                "• 2–5 alerts per day (max)\n"
                "• Real-time, time-sensitive\n"
                "• You can pause anytime with /pause"
            ),
            delay_seconds=4.0
        ),
        Message(
            content="You're all set 🚀\nWe'll notify you as soon as something good drops.",
            delay_seconds=6.0
        ),
    ]
)

