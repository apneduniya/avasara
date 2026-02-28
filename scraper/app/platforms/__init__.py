"""
Platforms module for scraper service.

Platform adapters fetch data from external sources and convert them
into opportunity data for processing.
"""

from app.platforms.superteam import (
    SuperteamAPIRoutes,
    SuperteamBountyListingResourceHub,
    SuperteamProjectsListingResourceHub,
)
from app.platforms.luma import LumaCalendarResourceHub, LumaAPIRoutes
from app.platforms.karma import KarmaGrantsResourceHub, KarmaAPIRoutes
from app.platforms.peerlist import PeerlistJobsResourceHub, PeerlistAPIRoutes
from app.platforms.firstdollar import FirstDollarBountiesResourceHub, FirstDollarJobsResourceHub, FirstDollarAPIRoutes

__all__ = [
    "SuperteamBountyListingResourceHub",
    "SuperteamProjectsListingResourceHub",
    "SuperteamAPIRoutes",
    "LumaCalendarResourceHub", 
    "LumaAPIRoutes",
    "KarmaGrantsResourceHub",
    "KarmaAPIRoutes",
    "PeerlistJobsResourceHub",
    "PeerlistAPIRoutes",
    "FirstDollarBountiesResourceHub",
    "FirstDollarJobsResourceHub",
    "FirstDollarAPIRoutes",
]
