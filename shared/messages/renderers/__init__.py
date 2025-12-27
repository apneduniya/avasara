"""
Platform-specific message renderers.

Renderers format messages for specific platforms (Telegram, Slack, Discord).
"""

from shared.messages.renderers.base import BaseRenderer
from shared.messages.renderers.telegram import TelegramRenderer

__all__ = ["BaseRenderer", "TelegramRenderer"]

