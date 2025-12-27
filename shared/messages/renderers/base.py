"""
Base renderer abstract class for platform-specific message formatting.
"""

import typing as t
from abc import ABC, abstractmethod

from shared.messages.types import Message, Platform


class BaseRenderer(ABC):
    """
    Abstract base class for platform-specific message renderers.
    
    Each platform (Telegram, Slack, Discord) should have its own renderer
    that formats messages according to platform-specific conventions.
    """
    
    def __init__(self, platform: Platform):
        """
        Initialize the renderer.
        
        Args:
            platform: The platform this renderer is for
        """
        self.platform = platform
    
    @abstractmethod
    def render(self, message: Message, variables: dict[str, t.Any] | None = None) -> str:
        """
        Render a message for the target platform.
        
        This method should:
        1. Interpolate variables in the message content
        2. Apply platform-specific formatting (emojis, markdown, etc.)
        3. Return the formatted message string
        
        Args:
            message: The message to render
            variables: Additional variables for interpolation
            
        Returns:
            Formatted message string ready to send
        """
        pass
    
    @abstractmethod
    def format_text(self, text: str) -> str:
        """
        Apply platform-specific text formatting.
        
        Args:
            text: Raw text to format
            
        Returns:
            Formatted text
        """
        pass

