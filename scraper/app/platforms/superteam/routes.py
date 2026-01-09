from enum import Enum


class SuperteamAPIRoutes(Enum):
    """
    Enum for superteam API routes
    """

    BASE = "https://earn.superteam.fun/api"

    SUPERTEAM_BOUNTY_LISTINGS = "/listings"
    SUPERTEAM_BOUNTY_LISTINGS_DETAILS = "/listings/details"


