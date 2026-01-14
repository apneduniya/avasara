"""
Telegram-specific message renderer.

Formats messages for Telegram, preserving emojis and supporting
Telegram's Markdown formatting.
"""

from shared.messages.renderers.base import BaseRenderer
from shared.messages.types import Message, Platform
import typing as t


class TelegramRenderer(BaseRenderer):
    """
    Renderer for Telegram messages.
    
    Telegram supports:
    - Emojis (preserved as-is)
    - Markdown formatting (*bold*, _italic_, `code`, [links](url))
    - Line breaks
    """
    
    def __init__(self):
        """Initialize the Telegram renderer."""
        super().__init__(Platform.TELEGRAM)
    
    def render(self, message: Message, variables: dict[str, t.Any] | None = None) -> str:
        """
        Render a message for Telegram.
        
        Args:
            message: The message to render
            variables: Additional variables for interpolation
            
        Returns:
            Formatted message string for Telegram
        """
        # First interpolate variables
        rendered_content = message.render(variables)
        
        # Apply Telegram-specific formatting
        formatted = self.format_text(rendered_content)
        
        return formatted
    
    def format_text(self, text: str) -> str:
        """
        Apply Telegram-specific text formatting.
        
        Telegram supports Markdown, so we preserve:
        - Emojis (already in text)
        - Markdown syntax (*bold*, _italic_, etc.)
        - Line breaks
        
        Args:
            text: Raw text to format
            
        Returns:
            Formatted text for Telegram
        """
        # Telegram preserves most formatting as-is
        # We just ensure proper line breaks and return
        return text.strip()

