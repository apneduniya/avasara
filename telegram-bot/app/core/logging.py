"""
Logging configuration for the telegram-bot service.
"""

import logging
import sys
from infra.config import config


# Create a module-level logger for use throughout the telegram-bot app
logger = logging.getLogger("telegram-bot")


def setup_logging():
    """Configure logging for the telegram-bot service."""
    log_level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Configure the telegram-bot logger
    logger.setLevel(log_level)
    
    # Reduce noise from third-party libraries
    logging.getLogger("aio_pika").setLevel(logging.WARNING)
    logging.getLogger("aiormq").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)
