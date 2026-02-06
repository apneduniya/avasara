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
            content="I'm Avasara. I'm now officially your scout ⚡️",
            delay_seconds=0.0
        ),
        Message(
            content=(
                "I'll be scanning 24/7. When I find an opportunity that fits your stack perfectly, I'll drop it here.\n\n"
                "No noise, just matches. 🔍"
            ),
            delay_seconds=2.0
        ),
        Message(
            content="I'm on it. You focus on building. 🛠️",
            delay_seconds=4.0
        ),
    ]
)
