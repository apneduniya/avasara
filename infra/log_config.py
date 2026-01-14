import json
import logging
import sys
import os
from contextvars import ContextVar
from logging.handlers import RotatingFileHandler
from typing import override

from infra.config import config

# Context variable for request ID
request_id_context: ContextVar[str] = ContextVar('request_id', default='')

# Log colors
LOG_COLORS = {
    "DEBUG": "cyan",
    "INFO": "green",
    "WARNING": "yellow",
    "ERROR": "red",
    "CRITICAL": "red,bg_white",
}


# Try to import colorlog, fallback to regular logging if not available
_colorlog_module = None
_colorlog_available = False
try:
    import colorlog as _colorlog_module
    _colorlog_available = True
except ImportError:
    pass

COLOR_AVAILABLE: bool = _colorlog_available

INFO_LOG_FORMAT = "[%(request_id)s] %(levelname)s\t%(message)s"
DEBUG_LOG_FORMAT = "[%(request_id)s] %(asctime)s\t%(levelname)s\t(%(filename)s:%(lineno)d)\t%(message)s"

# Colorful format for console output - only levelname gets color
COLOR_LOG_FORMAT = "[%(request_id)s] %(log_color)s%(levelname)s%(reset)s\t%(message)s"
COLOR_DEBUG_FORMAT = "[%(request_id)s] %(asctime)s\t%(log_color)s%(levelname)s%(reset)s\t(%(filename)s:%(lineno)d)\t%(message)s"


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging in production"""
    
    @override
    def format(self, record: logging.LogRecord) -> str:
        log_data: dict[str, object] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "no-req-id"),
        }
        
        # Add location info in debug mode
        if record.levelno == logging.DEBUG:
            log_data["file"] = f"{record.filename}:{record.lineno}"
            log_data["function"] = record.funcName
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add any custom attributes (excluding standard logging attributes)
        standard_attrs = {
            "name", "msg", "args", "created", "filename", "funcName",
            "levelname", "levelno", "lineno", "module", "msecs", "message",
            "pathname", "process", "processName", "relativeCreated", "thread",
            "threadName", "exc_info", "exc_text", "stack_info", "request_id"
        }
        for key, value in record.__dict__.items():  # pyright: ignore[reportAny]
            if key not in standard_attrs and not key.startswith("_"):
                log_data[key] = value
        
        return json.dumps(log_data)


class RequestIDFilter(logging.Filter):
    """Filter to add request ID to log records"""
    
    @override
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_context.get('')[:8] if request_id_context.get('') else 'no-req-id'
        return True

# Create logger
logger = logging.getLogger("server_logger")
logger.setLevel(config.LOG_LEVEL)
logger.propagate = False  # Prevent duplicate logs from root logger

# Add request ID filter
request_id_filter = RequestIDFilter()
logger.addFilter(request_id_filter)

# Determine if we should use JSON logging
use_json = config.LOG_FORMAT.lower() == "json"
is_production = config.ENVIRONMENT.lower() == "production"
is_development = config.ENVIRONMENT.lower() == "development"

# Set console handler level based on environment
console_level = logging.DEBUG if is_development else logging.INFO

# Create console handler
if use_json:
    # JSON logging for production (structured logging)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    console_handler.setFormatter(JSONFormatter())
elif COLOR_AVAILABLE and _colorlog_module is not None and not is_production:
    # Colorful console handler for development
    console_handler = _colorlog_module.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    
    # Color scheme for different log levels - only the levelname gets colored
    color_formatter = _colorlog_module.ColoredFormatter(
        COLOR_DEBUG_FORMAT if config.LOG_LEVEL == "DEBUG" else COLOR_LOG_FORMAT,
        datefmt=None,
        reset=False,  # Don't reset colors after each field
        log_colors=LOG_COLORS,
        secondary_log_colors={},
        style='%'
    )
    console_handler.setFormatter(color_formatter)
else:
    # Fallback to regular console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    
    # Regular formatter for console
    console_formatter = logging.Formatter(
        DEBUG_LOG_FORMAT if is_development else INFO_LOG_FORMAT
    )
    console_handler.setFormatter(console_formatter)

# Create logs directory with error handling
log_directory = config.LOGS_DIR
try:
    os.makedirs(log_directory, exist_ok=True)
except OSError as e:
    # Use print since logger handlers aren't set up yet
    print(f"Warning: Failed to create log directory {log_directory}: {e}", file=sys.stderr)

# Create file handler with rotation (10MB per file, keep 5 backups)
try:
    file_handler = RotatingFileHandler(
        f"{log_directory}/server.log",
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.INFO)  # File always logs INFO and above
    
    # Use JSON formatter for file if configured, otherwise text
    if use_json:
        file_formatter = JSONFormatter()
    else:
        file_formatter = logging.Formatter(
            DEBUG_LOG_FORMAT if is_development else INFO_LOG_FORMAT
        )
    file_handler.setFormatter(file_formatter)
except OSError as e:
    logger.warning(f"Failed to create file handler: {e}")
    file_handler = None

# Adding handlers to logger
logger.addHandler(console_handler)
if file_handler:
    logger.addHandler(file_handler)