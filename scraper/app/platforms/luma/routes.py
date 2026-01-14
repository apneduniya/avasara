from enum import Enum


class LumaAPIRoutes(Enum):
    """Enum for Luma API routes."""

    BASE = "https://api2.luma.com/calendar"

    CALENDAR_ITEMS = "/get-items"
