"""Core module for ranker service."""

__all__ = ["setup_logging"]

# Import function directly to avoid circular imports
def setup_logging():
    from app.core.logging import setup_logging as _setup_logging
    return _setup_logging()
