"""
Logging configuration for the ranker service.
"""

import logging
import sys
from infra.log_config import RequestIDFilter
from infra.config import config


def setup_logging():
    """Configure logging for the ranker service."""
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    
    # Add request ID filter to root logger
    request_id_filter = RequestIDFilter()
    logging.getLogger().addFilter(request_id_filter)
    
    # Reduce noise from third-party libraries
    logging.getLogger("aio_pika").setLevel(logging.WARNING)
    logging.getLogger("aiormq").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


logger = logging.getLogger(__name__)

