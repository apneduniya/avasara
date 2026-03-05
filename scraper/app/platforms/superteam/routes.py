from enum import Enum


class SuperteamAPIRoutes(Enum):
    """Enum for superteam API routes"""

    BASE = "https://superteam.fun/api"

    SUPERTEAM_LISTINGS = "/listings"
    SUPERTEAM_LISTINGS_DETAILS = "/listings/details"

    SUPERTEAM_PROJECT_LISTINGS = "/listings"
    SUPERTEAM_PROJECT_LISTINGS_DETAILS = "/listings/details"

    SUPERTEAM_BOUNTY_LISTINGS = "/listings"
    SUPERTEAM_BOUNTY_LISTINGS_DETAILS = "/listings/details"
