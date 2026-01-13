"""
Platforms module for scraper service.

Platform adapters fetch data from external sources and convert them
into opportunity data for processing.
"""

from app.platforms.superteam import SuperteamBountyListingResourceHub, SuperteamAPIRoutes
from app.platforms.luma import LumaCalendarResourceHub, LumaAPIRoutes
from app.platforms.karma import KarmaGrantsResourceHub, KarmaAPIRoutes

__all__ = [
    "SuperteamBountyListingResourceHub",
    "SuperteamAPIRoutes",
    "LumaCalendarResourceHub", 
    "LumaAPIRoutes",
    "KarmaGrantsResourceHub",
    "KarmaAPIRoutes",
]
