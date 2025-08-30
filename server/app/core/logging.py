import logging
import sys
import os

from app.config.settings import config

# Log colors
LOG_COLORS = {
    "DEBUG": "cyan",
    "INFO": "green",
    "WARNING": "yellow",
    "ERROR": "red",
    "CRITICAL": "red,bg_white",
}


# Try to import colorlog, fallback to regular logging if not available
try:
    import colorlog
    COLOR_AVAILABLE = True
except ImportError:
    COLOR_AVAILABLE = False

INFO_LOG_FORMAT = "%(levelname)s\t%(message)s"
DEBUG_LOG_FORMAT = "%(asctime)s\t%(levelname)s\t(%(filename)s:%(lineno)d)\t%(message)s"

# Colorful format for console output - only levelname gets color
COLOR_LOG_FORMAT = "%(log_color)s%(levelname)s%(reset)s\t%(message)s"
COLOR_DEBUG_FORMAT = "%(asctime)s\t%(log_color)s%(levelname)s%(reset)s\t(%(filename)s:%(lineno)d)\t%(message)s"

# Create logger
logger = logging.getLogger("server_logger")
logger.setLevel(config.LOG_LEVEL)

# Create console handler with colors
if COLOR_AVAILABLE:
    # Colorful console handler
    console_handler = colorlog.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    
    # Color scheme for different log levels - only the levelname gets colored
    color_formatter = colorlog.ColoredFormatter(
        COLOR_DEBUG_FORMAT if config.ENVIRONMENT == "development" else COLOR_LOG_FORMAT,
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
    console_handler.setLevel(logging.DEBUG)
    
    # Regular formatter for console
    console_formatter = logging.Formatter(
        DEBUG_LOG_FORMAT if config.ENVIRONMENT == "development" else INFO_LOG_FORMAT
    )
    console_handler.setFormatter(console_formatter)

# Create logs directory
log_directory = config.LOGS_DIR
os.makedirs(log_directory, exist_ok=True)
file_handler = logging.FileHandler(f"{log_directory}/server.log", encoding="utf-8")
file_handler.setLevel(logging.INFO)

# Create formatter for file handler (no colors in files)
file_formatter = logging.Formatter(DEBUG_LOG_FORMAT if config.ENVIRONMENT == "development" else INFO_LOG_FORMAT)
file_handler.setFormatter(file_formatter)

# Adding handlers to logger
logger.addHandler(console_handler)
logger.addHandler(file_handler)