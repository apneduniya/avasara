"""
Notification message formatters.

This module contains formatters for different types of notifications
sent to users (opportunities, onboarding, guidance, etc.).
"""

from .enriched_opportunity import EnrichedOpportunityFormatter

__all__ = ["EnrichedOpportunityFormatter"]