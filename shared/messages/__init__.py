"""
Shared message infrastructure for multi-platform notifications.

This module provides the core types and abstractions for message handling
across different platforms (Telegram, Slack, Discord, etc.).
"""

from shared.messages.types import Message, MessageSuite, Platform, UserStage

__all__ = ["Message", "MessageSuite", "Platform", "UserStage"]