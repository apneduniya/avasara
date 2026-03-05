"""
Notification message formatters.

This module contains formatters for different types of notifications
sent to users (opportunities, onboarding, guidance, etc.).
"""

from .base import BaseOpportunityFormatter, FormatContext
from .resolver import FormatResolver
from .compact_opportunity import CompactFormat
from .rich_opportunity import RichFormat

__all__ = [
    "BaseOpportunityFormatter",
    "FormatContext",
    "FormatResolver",
    "CompactFormat",
    "RichFormat"
]
