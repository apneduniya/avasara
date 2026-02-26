"""
Pydantic models for Luma API responses.
Supports both /get-items and /get-paginated-items endpoints.
"""

from typing import Optional, List, Dict, Any, Literal, Union
from pydantic import BaseModel, Field


class Coordinate(BaseModel):
    """Coordinate model for latitude/longitude."""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    lat: Optional[float] = Field(None, alias="lat")  # Alternative field name
    lng: Optional[float] = Field(None, alias="lng")  # Alternative field name
    lon: Optional[float] = Field(None, alias="lon")  # Alternative field name


class GeoAddressInfo(BaseModel):
    """Geographic address information."""
    mode: Optional[str] = None
    city: Optional[str] = None
    city_state: Optional[str] = None
    address: Optional[str] = None
    sublocality: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None
    country_code: Optional[str] = None
    full_address: Optional[str] = None
    short_address: Optional[str] = None
    place_id: Optional[str] = None
    description: Optional[str] = None
    type: Optional[str] = None
    apple_maps_place_id: Optional[str] = None
    coordinate: Optional[Coordinate] = None
    coordinates: Optional[Coordinate] = None


class VirtualInfo(BaseModel):
    """Virtual event information."""
    has_access: Optional[bool] = None


class Price(BaseModel):
    """Price information."""
    cents: Optional[int] = None
    currency: Optional[str] = None
    is_flexible: Optional[bool] = None


class CurrencyInfo(BaseModel):
    """Currency information."""
    currency: Optional[str] = None
    decimals: Optional[int] = None


class TicketInfo(BaseModel):
    """Ticket information."""
    price: Optional[Price] = None
    is_free: Optional[bool] = None
    max_price: Optional[Price] = None
    is_sold_out: Optional[bool] = None
    spots_remaining: Optional[int] = None
    is_near_capacity: Optional[bool] = None
    require_approval: Optional[bool] = None
    currency_info: Optional[CurrencyInfo] = None


class RefundPolicy(BaseModel):
    """Refund policy information."""
    type: Optional[str] = None
    content: Optional[List[Dict[str, Any]]] = None


class PersonalUser(BaseModel):
    """Personal user information."""
    api_id: Optional[str] = None
    avatar_url: Optional[str] = None
    bio_short: Optional[str] = None
    instagram_handle: Optional[str] = None
    is_verified: Optional[bool] = None
    last_online_at: Optional[str] = None
    linkedin_handle: Optional[str] = None
    name: Optional[str] = None
    tiktok_handle: Optional[str] = None
    timezone: Optional[str] = None
    twitter_handle: Optional[str] = None
    username: Optional[str] = None
    website: Optional[str] = None
    youtube_handle: Optional[str] = None


class Calendar(BaseModel):
    """Calendar information."""
    access_level: Optional[str] = None
    api_id: Optional[str] = None
    avatar_url: Optional[str] = None
    coordinate: Optional[Coordinate] = None
    cover_image_url: Optional[str] = None
    description_short: Optional[str] = None
    event_submission_restriction: Optional[str] = None
    geo_city: Optional[str] = None
    geo_country: Optional[str] = None
    geo_region: Optional[str] = None
    google_measurement_id: Optional[str] = None
    instagram_handle: Optional[str] = None
    is_blocked: Optional[bool] = None
    launch_status: Optional[str] = None
    linkedin_handle: Optional[str] = None
    luma_plus_active: Optional[bool] = None
    meta_pixel_id: Optional[str] = None
    name: Optional[str] = None
    personal_user_api_id: Optional[str] = None
    refund_policy: Optional[RefundPolicy] = None
    slug: Optional[str] = None
    social_image_url: Optional[str] = None
    stripe_account_id: Optional[str] = None
    tax_config: Optional[Dict[str, Any]] = None
    tiktok_handle: Optional[str] = None
    timezone: Optional[str] = None
    tint_color: Optional[str] = None
    track_meta_ads_from_luma: Optional[bool] = None
    twitter_handle: Optional[str] = None
    verified_at: Optional[str] = None
    website: Optional[str] = None
    youtube_handle: Optional[str] = None
    is_personal: Optional[bool] = None
    personal_user: Optional[PersonalUser] = None


class Host(BaseModel):
    """Host information."""
    api_id: Optional[str] = None
    avatar_url: Optional[str] = None
    bio_short: Optional[str] = None
    instagram_handle: Optional[str] = None
    is_verified: Optional[bool] = None
    last_online_at: Optional[str] = None
    linkedin_handle: Optional[str] = None
    name: Optional[str] = None
    tiktok_handle: Optional[str] = None
    timezone: Optional[str] = None
    twitter_handle: Optional[str] = None
    username: Optional[str] = None
    website: Optional[str] = None
    youtube_handle: Optional[str] = None


class FeaturedCity(BaseModel):
    """Featured city information."""
    api_id: Optional[str] = None
    name: Optional[str] = None
    slug: Optional[str] = None


class GeoAddressJson(BaseModel):
    """Geo address JSON (for external events)."""
    city: Optional[str] = None
    type: Optional[str] = None
    region: Optional[str] = None
    address: Optional[str] = None
    country: Optional[str] = None
    place_id: Optional[str] = None
    city_state: Optional[str] = None
    description: Optional[str] = None
    sublocality: Optional[str] = None
    country_code: Optional[str] = None
    full_address: Optional[str] = None
    short_address: Optional[str] = None
    apple_maps_place_id: Optional[str] = None


class Event(BaseModel):
    """Event information."""
    api_id: Optional[str] = None
    calendar_api_id: Optional[str] = None
    cover_url: Optional[str] = None
    end_at: Optional[str] = None
    event_type: Optional[str] = None
    hide_rsvp: Optional[bool] = None
    location_type: Optional[str] = None
    name: Optional[str] = None
    one_to_one: Optional[bool] = None
    recurrence_id: Optional[str] = None
    show_guest_list: Optional[bool] = None
    start_at: Optional[str] = None
    timezone: Optional[str] = None
    url: Optional[str] = None
    user_api_id: Optional[str] = None
    visibility: Optional[str] = None
    virtual_info: Optional[VirtualInfo] = None
    geo_address_info: Optional[GeoAddressInfo] = None
    geo_address_visibility: Optional[str] = None
    coordinate: Optional[Coordinate] = None
    waitlist_enabled: Optional[bool] = None
    waitlist_status: Optional[str] = None
    
    # External event fields
    duration_interval: Optional[str] = None
    geo_address_json: Optional[GeoAddressJson] = None
    host: Optional[str] = None


class CoverImagePalette(BaseModel):
    """Cover image palette."""
    neutral: Optional[List[Dict[str, Any]]] = None
    vibrant: Optional[List[Dict[str, Any]]] = None


class CoverImage(BaseModel):
    """Cover image information."""
    colors: Optional[List[str]] = None
    palette: Optional[CoverImagePalette] = None


class CalendarEntry(BaseModel):
    """Calendar entry (single event in the response)."""
    api_id: Optional[str] = None
    event: Optional[Event] = None
    cover_image: Optional[CoverImage] = None
    calendar: Optional[Calendar] = None
    start_at: Optional[str] = None
    hosts: Optional[List[Host]] = None
    guest_count: Optional[int] = None
    ticket_count: Optional[int] = None
    ticket_info: Optional[TicketInfo] = None
    featured_guests: Optional[List[Host]] = None
    role: Optional[str] = None
    waitlist_active: Optional[bool] = None
    featured_city: Optional[FeaturedCity] = None
    calendar_api_id: Optional[str] = None
    is_manager: Optional[bool] = None
    platform: Optional[Literal["luma", "external"]] = None
    status: Optional[str] = None
    submitted_by_user_api_id: Optional[str] = None
    tags: Optional[List[Union[str, Dict[str, Any]]]] = None 


class LumaGetItemsResponse(BaseModel):
    """Response model for /get-items endpoint."""
    entries: List[CalendarEntry]
    has_more: Optional[bool] = False


class LumaPaginatedResponse(BaseModel):
    """Response model for /get-paginated-items endpoint."""
    entries: List[CalendarEntry]
    has_more: Optional[bool] = False
    next_cursor: Optional[str] = None
    total_count: Optional[int] = None
    page: Optional[int] = None
    page_size: Optional[int] = None


class LumaEventDetailsResponse(CalendarEntry):
    """Response model for /event/get endpoint."""
    description_mirror: Optional[Dict[str, Any]] = None
    has_available_ticket_types: Optional[bool] = None

    def get_description_text(self) -> str:
        """Extract plain text from description_mirror."""
        if not self.description_mirror or not isinstance(self.description_mirror, dict):
            return ""
        
        text_parts = []
        
        def extract_text(node: Any):
            if isinstance(node, dict):
                if node.get("type") == "text" and "text" in node:
                    text_parts.append(node.get("text", ""))
                elif node.get("type") == "hard_break":
                    text_parts.append("\n")
                if "content" in node and isinstance(node["content"], list):
                    for child in node["content"]:
                        extract_text(child)
                    if node.get("type") == "paragraph":
                        text_parts.append("\n\n")
            elif isinstance(node, list):
                for child in node:
                    extract_text(child)

        extract_text(self.description_mirror)
        return "".join(text_parts).strip()

