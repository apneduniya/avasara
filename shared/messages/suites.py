"""
Message suite definitions for different user stages.

Each suite contains a sequence of messages with timing and content
optimized for specific user lifecycle stages.
"""

from shared.messages.types import Message, MessageSuite, Platform, UserStage


# First Touch Connection Suite
# 3-message sequence for when a user first connects their Telegram account
FIRST_TOUCH_CONNECTION = MessageSuite(
    suite_id="first_touch_connection",
    stage=UserStage.FIRST_TOUCH,
    platform=None,  # Platform-agnostic by default
    messages=[
        # Message 1: Confirmation (sent immediately)
        Message(
            content="✅ Telegram connected successfully!\n\nThis is where you'll receive real-time opportunities from Avasara.",
            delay_seconds=0.0,
        ),
        # Message 2: What to expect (sent after 2 seconds)
        Message(
            content="Here's what you'll get here 👇\n• Relevant bounties, grants, events & gigs\n• Handpicked based on your skills\n• No spam. Only signal.",
            delay_seconds=2.0,
        ),
        # Message 3: Expectation setting (sent after 4 seconds from start)
        Message(
            content="⏱ You'll start receiving opportunities soon.\n\nWe usually send:\n• 2–5 high-quality alerts per day\n• Only when it matches your profile",
            delay_seconds=4.0,
        ),
    ],
)

# Registry of all message suites
# Add new suites here as they are created
MESSAGE_SUITE_REGISTRY: dict[str, MessageSuite] = {
    "first_touch_connection": FIRST_TOUCH_CONNECTION,
}


def get_suite(suite_id: str) -> MessageSuite | None:
    """
    Get a message suite by ID.
    
    Args:
        suite_id: The suite identifier
        
    Returns:
        MessageSuite if found, None otherwise
    """
    return MESSAGE_SUITE_REGISTRY.get(suite_id)


def get_suite_by_stage(stage: UserStage, platform: Platform | None = None) -> MessageSuite | None:
    """
    Get a message suite by user stage and optionally platform.
    
    Args:
        stage: The user lifecycle stage
        platform: Optional platform filter
        
    Returns:
        MessageSuite if found, None otherwise
    """
    for suite in MESSAGE_SUITE_REGISTRY.values():
        if suite.stage == stage:
            if platform is None or suite.platform is None or suite.platform == platform:
                return suite
    return None

