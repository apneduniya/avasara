"""
Standardized timestamp utilities for all Avasara services.

All timestamps are UTC-based for consistency across services.
Convert to local timezone only at display time.
"""

from datetime import datetime, timezone
from typing import Optional, Union
import re

# Type aliases
UTCDateTime = datetime
TimestampStr = str

# Factory functions
def utc_now() -> UTCDateTime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)

def utc_timestamp() -> float:
    """Get current UTC timestamp as float."""
    return utc_now().timestamp()

# Parsing utilities
def parse_iso(iso_string: str) -> UTCDateTime:
    """Parse ISO format string to UTC datetime."""
    dt = datetime.fromisoformat(iso_string.replace('Z', '+00:00'))
    return dt.astimezone(timezone.utc)

def parse_timestamp(timestamp: Union[float, int]) -> UTCDateTime:
    """Parse Unix timestamp to UTC datetime."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)

def ensure_utc(dt: datetime) -> UTCDateTime:
    """Ensure datetime is UTC timezone-aware."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

# Formatting utilities
def to_iso(dt: UTCDateTime) -> TimestampStr:
    """Format UTC datetime to ISO string."""
    return dt.isoformat()

def to_timestamp(dt: UTCDateTime) -> float:
    """Convert UTC datetime to Unix timestamp."""
    return dt.timestamp()

# Validation
def is_utc(dt: datetime) -> bool:
    """Check if datetime is UTC timezone-aware."""
    return dt.tzinfo == timezone.utc

# Default factory for Pydantic fields
def default_utc_factory():
    """Default factory for Pydantic datetime fields."""
    return utc_now()
