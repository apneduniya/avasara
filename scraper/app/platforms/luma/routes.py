from enum import Enum


class LumaAPIRoutes(Enum):
    """Enum for Luma API routes."""

    BASE = "https://api2.luma.com"
    
    CALENDAR_ITEMS = "/calendar/get-items"
    DISCOVER_EVENTS = "/discover/get-paginated-events"
    GET_EVENT_DETAILS = "/event/get"
