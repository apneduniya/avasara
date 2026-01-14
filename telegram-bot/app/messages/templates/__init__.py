"""
Message templates for user communication.

This module contains the actual message content for different user lifecycle stages.
"""

from .onboarding import FIRST_TOUCH_CONNECTION_SUITE
from .guidance import PROFILE_INCOMPLETE_SUITE, FIRST_MATCH_SUITE

__all__ = [
    "FIRST_TOUCH_CONNECTION_SUITE",
    "PROFILE_INCOMPLETE_SUITE",
    "FIRST_MATCH_SUITE",
]