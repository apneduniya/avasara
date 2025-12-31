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
                "🎉 *Your first match!*\n\n"
                "This opportunity matched because of: {matched_skills}\n\n"
                "The more skills you add, the better your matches will be."
            ),
            delay_seconds=0.0
        ),
    ]
)

