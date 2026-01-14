"""
Shared utility functions used across services.
"""

from .slug import generate_slug
from .opportunity_link import get_custom_opportunity_link

__all__ = ["generate_slug", "get_custom_opportunity_link"]