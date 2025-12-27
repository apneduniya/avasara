"""
Message suite system for multi-platform notifications.

This module provides a flexible, extensible system for managing
user-facing messages across different platforms (Telegram, Slack, Discord).
"""

from shared.messages.types import Message, MessageSuite, Platform, UserStage

__all__ = ["Message", "MessageSuite", "Platform", "UserStage"]

