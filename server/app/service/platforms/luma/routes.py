from enum import Enum


class LumaAPIRoutes(Enum):
    """
    Enum for Luma API routes.
    Kept centralized so adding new endpoints (search, nearby, etc.) does not duplicate strings.
    """

    BASE = "https://api2.luma.com/calendar"

    # Calendar-based fetch
    CALENDAR_ITEMS = "/get-items"

