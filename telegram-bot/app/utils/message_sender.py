"""
Utility for sending message suites with configurable delays.

This module provides functionality to:
- Load message suites by ID or stage
- Apply platform-specific rendering
- Send messages with configured delays
- Handle variable interpolation
"""

import asyncio
import typing as t

from aiogram import Bot

from shared.messages.types import MessageSuite, Platform
from shared.messages.suites import get_suite
from shared.messages.renderers.telegram import TelegramRenderer
from app.core.logging import logger
from app.provider.bot import get_bot


class MessageSender:
    """
    Utility class for sending message suites to users.
    
    Handles:
    - Loading message suites
    - Platform-specific rendering
    - Sending messages with delays
    - Variable interpolation
    """
    
    def __init__(self, platform: Platform = Platform.TELEGRAM):
        """
        Initialize the message sender.
        
        Args:
            platform: Target platform for rendering
        """
        self.platform = platform
        self.renderer = TelegramRenderer()  # For now, only Telegram is supported
        self.bot: Bot | None = None
    
    async def send_suite(
        self,
        suite: MessageSuite | str,
        chat_id: int,
        variables: dict[str, t.Any] | None = None,
        bot: Bot | None = None,
    ) -> None:
        """
        Send a message suite to a user.
        
        Args:
            suite: MessageSuite instance or suite_id string
            chat_id: Telegram chat ID to send messages to
            variables: Variables for message interpolation
            bot: Optional bot instance (uses get_bot() if not provided)
        """
        # Resolve suite if string ID provided
        resolved_suite: MessageSuite
        if isinstance(suite, str):
            maybe_suite = get_suite(suite)
            if maybe_suite is None:
                logger.error(f"Message suite '{suite}' not found")
                return
            resolved_suite = maybe_suite
        else:
            resolved_suite = suite
        
        # Get bot instance
        if bot is None:
            bot = get_bot()
        self.bot = bot
        
        # Get messages for the platform
        messages = resolved_suite.get_messages_for_platform(self.platform)
        
        # Track previous delay to calculate relative wait time
        previous_delay = 0.0
        
        # Send each message with its delay
        for message in messages:
            # Calculate how long to wait (absolute delay from start)
            current_delay = message.delay_seconds
            wait_time = current_delay - previous_delay
            
            # Wait for the delay (relative to previous message)
            if wait_time > 0:
                await asyncio.sleep(wait_time)
            
            # Render the message
            rendered = self.renderer.render(message, variables)
            
            # Send the message
            try:
                await bot.send_message(
                    chat_id=chat_id,
                    text=rendered,
                    disable_web_page_preview=False,
                )
                logger.debug(f"Sent message to chat_id {chat_id} (delay: {current_delay}s from start)")
            except Exception as e:
                logger.error(f"Failed to send message to chat_id {chat_id}: {e}")
                # Continue with next message even if one fails
            
            # Update previous delay for next iteration
            previous_delay = current_delay

