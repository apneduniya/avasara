"""Bot provider

This module provides a bot instance for the application which helps to not create a new instance of the bot in each module.
(As Telegram only allows a single bot instance to be running at any given time for a specific bot token)
"""

import typing as t
import aiohttp

from app.core.logging import logger
from app.core.config import config
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession


_bot: t.Optional[Bot] = None


class CustomAiohttpSession(AiohttpSession):
    """Custom AiohttpSession with configured timeouts and connector settings.
    
    This class extends AiohttpSession to customize:
    - Request timeout (passed to BaseSession)
    - ClientSession timeout (for connection timeouts)
    - TCPConnector settings (connection pooling, DNS cache, etc.)
    """
    
    def __init__(self, **kwargs: t.Any) -> None:
        """Initialize custom session with timeout and connector configuration."""
        # Extract timeout settings (BaseSession expects float, not ClientTimeout)
        timeout_float = float(config.TELEGRAM_BOT_TIMEOUT)
        
        # Store ClientTimeout for use in create_session
        self._client_timeout = aiohttp.ClientTimeout(
            total=config.TELEGRAM_BOT_TIMEOUT,
            connect=config.TELEGRAM_BOT_CONNECT_TIMEOUT,
            sock_read=config.TELEGRAM_BOT_TIMEOUT
        )
        
        # Initialize parent with timeout (as float for BaseSession)
        super().__init__(timeout=timeout_float, **kwargs)
        
        # Customize connector initialization settings
        # These will be used when create_session() creates the TCPConnector
        # Note: Only update parameters that TCPConnector accepts
        self._connector_init.update({
            "limit": 100,
            "ttl_dns_cache": 300,
            "force_close": False,
            "enable_cleanup_closed": True,
        })
    
    async def create_session(self) -> aiohttp.ClientSession:
        """Create ClientSession with custom timeout and connector settings.
        
        Overrides parent method to pass timeout to ClientSession constructor.
        """
        from aiohttp import ClientSession
        from aiohttp.hdrs import USER_AGENT
        from aiohttp.http import SERVER_SOFTWARE
        from aiogram.__meta__ import __version__
        
        if self._should_reset_connector:
            await self.close()
        
        if self._session is None or self._session.closed:
            self._session = ClientSession(
                connector=self._connector_type(**self._connector_init),
                timeout=self._client_timeout,  # Pass ClientTimeout to ClientSession
                headers={
                    USER_AGENT: f"{SERVER_SOFTWARE} aiogram/{__version__}",
                },
            )
            self._should_reset_connector = False
        
        return self._session


def _create_session() -> AiohttpSession:
    """Create a custom AiohttpSession with configured timeouts.
    
    This function creates a CustomAiohttpSession with custom timeout settings
    to handle network issues in Docker environments and slow connections.
    
    Returns:
        AiohttpSession: Configured session instance
    """
    return CustomAiohttpSession()


def get_bot() -> Bot:
    """Lazy initialization of the bot instance using a singleton pattern.
    
    This function ensures only one bot instance exists throughout the application lifecycle.
    The bot is initialized only when first requested, following the lazy initialization pattern.
    The bot is configured with custom timeout settings to handle network issues.
    
    Returns:
        Bot: The singleton bot instance
    """
    global _bot
    if _bot is None:
        logger.info("Initializing the Bot instance using the token.")
        logger.info(f"Configuring bot with timeout: {config.TELEGRAM_BOT_TIMEOUT}s, connect timeout: {config.TELEGRAM_BOT_CONNECT_TIMEOUT}s")
        session = _create_session()
        _bot = Bot(
            token=config.TELEGRAM_BOT_TOKEN,
            session=session
        )
    else:
        logger.info("Bot instance already initialized. Returning the existing instance.")
    return _bot