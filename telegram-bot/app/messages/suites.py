"""
Message suite definitions for different user stages.

Each suite contains a sequence of messages with timing and content
optimized for specific user lifecycle stages.
"""

from shared.messages.types import Message, MessageSuite, Platform, UserStage
from app.messages.templates.onboarding import FIRST_TOUCH_CONNECTION_SUITE
from app.messages.templates.guidance import PROFILE_INCOMPLETE_SUITE, FIRST_MATCH_SUITE


# Registry of all message suites
# Add new suites here as they are created
MESSAGE_SUITE_REGISTRY: dict[str, MessageSuite] = {
    "first_touch_connection": FIRST_TOUCH_CONNECTION_SUITE,
    "profile_incomplete": PROFILE_INCOMPLETE_SUITE,
    "first_match": FIRST_MATCH_SUITE,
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

