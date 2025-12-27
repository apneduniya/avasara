"""
Type definitions for the message suite system.
"""

import typing as t
from dataclasses import dataclass, field
from enum import Enum


class Platform(str, Enum):
    """Supported notification platforms."""
    TELEGRAM = "telegram"
    SLACK = "slack"
    DISCORD = "discord"


class UserStage(str, Enum):
    """User lifecycle stages for message suites."""
    FIRST_TOUCH = "first_touch"
    WELCOME_BACK = "welcome_back"
    PROFILE_INCOMPLETE = "profile_incomplete"
    # Future stages can be added here


@dataclass
class Message:
    """
    Represents a single message in a message suite.
    
    Attributes:
        content: The message text content (supports variable interpolation)
        delay_seconds: Delay before sending this message (default: 0)
        variables: Dictionary of variables for interpolation (e.g., {"username": "john"})
    """
    content: str
    delay_seconds: float = 0.0
    variables: dict[str, t.Any] = field(default_factory=dict)
    
    def render(self, variables: dict[str, t.Any] | None = None) -> str:
        """
        Render the message content with variable interpolation.
        
        Args:
            variables: Additional variables to merge with instance variables
            
        Returns:
            Rendered message string with variables interpolated
        """
        merged_vars = {**self.variables, **(variables or {})}
        rendered = self.content
        for key, value in merged_vars.items():
            rendered = rendered.replace(f"{{{key}}}", str(value))
        return rendered


@dataclass
class MessageSuite:
    """
    Represents a suite of messages for a specific user stage and platform.
    
    Attributes:
        suite_id: Unique identifier for this suite (e.g., "first_touch_connection")
        stage: User lifecycle stage this suite is for
        platform: Target platform (can be None for platform-agnostic)
        messages: List of messages in this suite
        platform_overrides: Optional platform-specific message overrides
    """
    suite_id: str
    stage: UserStage
    messages: list[Message]
    platform: Platform | None = None
    platform_overrides: dict[Platform, list[Message]] = field(default_factory=dict)
    
    def get_messages_for_platform(self, platform: Platform) -> list[Message]:
        """
        Get messages for a specific platform, using overrides if available.
        
        Args:
            platform: Target platform
            
        Returns:
            List of messages for the specified platform
        """
        if platform in self.platform_overrides:
            return self.platform_overrides[platform]
        return self.messages

