"""
Guidance message suites for user onboarding and profile completion.

These messages help users understand how to get better matches and complete their profiles.
"""

from shared.messages.types import Message, MessageSuite, UserStage, Platform


PROFILE_INCOMPLETE_SUITE = MessageSuite(
    suite_id="profile_incomplete",
    stage=UserStage.PROFILE_INCOMPLETE,
    platform=Platform.TELEGRAM,
    messages=[
        Message(
            content="📊 *Profile 40% complete*\n\nAdd 2 more skills for better matches!\nGo to: {frontend_url}/settings",
            delay_seconds=0.0
        ),
    ]
)


FIRST_MATCH_SUITE = MessageSuite(
    suite_id="first_match",
    stage=UserStage.FIRST_TOUCH,
    platform=Platform.TELEGRAM,
    messages=[
        Message(
            content=(
                "Found your first match! 🎯\n\n"
                "I noticed this fits your {matched_skills} skills.\n\n"
                "Want me to find more? Add a few more skills to your profile and I'll keep digging. 🛠️"
            ),
            delay_seconds=0.0
        ),
    ]
)
