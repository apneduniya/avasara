"""
Cache type enumeration for centralized cache system.

Defines all cache types used across the application.
"""

from enum import Enum


class CacheType(str, Enum):
    """Enumeration of cache types in the system."""
    
    FOR_YOU = "for_you"
    STATS = "stats"
    USER_PROFILE = "user_profile"
    
    # Easy to add more types in the future:
    # OPPORTUNITY_DETAILS = "opportunity_details"
    # USER_PREFERENCES = "user_preferences"

