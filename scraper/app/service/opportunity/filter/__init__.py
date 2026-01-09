"""
Opportunity filtering utilities.

This module contains filters for opportunities including:
- Deadline filtering
- Type/category filtering
- Location filtering
"""

from service.opportunity.filter.deadline import get_deadline_range, DEADLINE_WINDOWS_DAYS
from service.opportunity.filter.type import get_opportunity_types_for_category, OPPORTUNITY_TYPE_MAPPING
from service.opportunity.filter.location import LocationFilter

__all__ = [
    "get_deadline_range",
    "DEADLINE_WINDOWS_DAYS",
    "get_opportunity_types_for_category",
    "OPPORTUNITY_TYPE_MAPPING",
    "LocationFilter",
]

