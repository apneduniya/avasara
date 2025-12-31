import logging
import sys
import os
from contextvars import ContextVar
from app.core.config import config

# Context variable for request ID (for consistency with server)
request_id_context: ContextVar[str] = ContextVar('request_id', default='')

# Standardized log formats matching server format
INFO_LOG_FORMAT = "[%(request_id)s] %(levelname)s\t%(message)s"
DEBUG_LOG_FORMAT = "[%(request_id)s] %(asctime)s\t%(levelname)s\t(%(filename)s:%(lineno)d)\t%(message)s"


class RequestIDFilter(logging.Filter):
    """Filter to add request ID to log records"""
    
    def filter(self, record):
        record.request_id = request_id_context.get('')[:8] if request_id_context.get('') else 'no-req-id'
        return True


# Create logger
logger = logging.getLogger("bot_logger")
logger.setLevel(config.LOG_LEVEL)

# Add request ID filter
request_id_filter = RequestIDFilter()
logger.addFilter(request_id_filter)

# Create console handler
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.DEBUG)

# Create logs directory
log_directory = config.LOGS_DIR
os.makedirs(log_directory, exist_ok=True)
file_handler = logging.FileHandler(f"{log_directory}/bot.log", encoding="utf-8")
file_handler.setLevel(logging.INFO)

# Create formatter and add it to handlers
formatter = logging.Formatter(DEBUG_LOG_FORMAT if config.ENVIRONMENT == "development" else INFO_LOG_FORMAT)
console_handler.setFormatter(formatter)
file_handler.setFormatter(formatter)

# Adding handlers to logger
logger.addHandler(console_handler)
logger.addHandler(file_handler)
