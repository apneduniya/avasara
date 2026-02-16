"""
Luma Calendar Entry Mapper.

Converts Luma API responses (both /get-items and /get-paginated-items) 
to opportunity dictionaries. Handles coordinate extraction from API response,
not relying on AI agent for lat/long.
"""

import typing as t
from typing import Optional

from app.core.logging import logger
from shared.constants.timestamp import UTCDateTime, parse_iso
from app.platforms.luma.models import (
    CalendarEntry,
    LumaGetItemsResponse,
    LumaPaginatedResponse,
    Calendar,
)

OpportunityDict = t.Dict[str, t.Any]


class LumaCalendarMapper:
    """Mapper class for converting Luma calendar entries to opportunity dictionaries."""

    @staticmethod
    def parse_response(data: dict) -> list[CalendarEntry]:
        """Parse API response into list of CalendarEntry models.
        
        Supports both /get-items and /get-paginated-items endpoints.
        
        Args:
            data: Raw API response dictionary
            
        Returns:
            List of CalendarEntry models
        """
        try:
            # Try paginated response first
            if "next_cursor" in data or "page" in data:
                response = LumaPaginatedResponse(**data)
            else:
                # Fallback to get-items response
                response = LumaGetItemsResponse(**data)
            
            return response.entries
        except Exception as e:
            logger.error(f"Failed to parse Luma API response: {e}")
            # Fallback: try to extract entries directly
            entries_data = data.get("entries", [])
            return [CalendarEntry(**entry) if isinstance(entry, dict) else entry for entry in entries_data]

    @staticmethod
    def _parse_datetime(value: Optional[str]) -> Optional[UTCDateTime]:
        """Parse datetime string to UTCDateTime."""
        if not value:
            return None
        try:
            cleaned = value.replace("Z", "+00:00") if isinstance(value, str) else value
            return parse_iso(cleaned)
        except Exception as exc:
            logger.warning(f"Unable to parse datetime: {value} ({exc})")
            return None

    @staticmethod
    def _extract_coordinates_from_model(entry: CalendarEntry) -> tuple[Optional[str], Optional[str]]:
        """Extract latitude and longitude from CalendarEntry model.
        
        This is the primary method - extracts from the parsed Pydantic model.
        Lat/long extraction happens here, NOT in AI agent.
        
        Args:
            entry: CalendarEntry Pydantic model
            
        Returns:
            Tuple of (latitude, longitude) as strings, or (None, None) if not found
        """
        # Check event.coordinate first (most common case)
        if entry.event and entry.event.coordinate:
            coord = entry.event.coordinate
            lat = coord.latitude or coord.lat
            lng = coord.longitude or coord.lng or coord.lon
            
            if lat is not None and lng is not None:
                try:
                    lat_str = str(float(lat))
                    lng_str = str(float(lng))
                    logger.debug(f"Extracted coordinates from event.coordinate: lat={lat_str}, lng={lng_str}")
                    return lat_str, lng_str
                except (ValueError, TypeError) as e:
                    logger.warning(f"Failed to convert coordinates to float: lat={lat}, lng={lng}, error={e}")
        
        return None, None

    @staticmethod
    def _extract_coordinates_from_dict(event: dict, entry: dict) -> tuple[Optional[str], Optional[str]]:
        """Extract coordinates from raw dict (fallback method).
        
        Used when working with raw dictionaries instead of Pydantic models.
        
        Args:
            event: Event dictionary
            entry: Entry dictionary
            
        Returns:
            Tuple of (latitude, longitude) as strings, or (None, None) if not found
        """
        # Check event.coordinate first
        coordinate = event.get("coordinate")
        
        # Fallback to entry.coordinate
        if not coordinate:
            coordinate = entry.get("coordinate")
        
        # Try geo_address_info as last fallback
        if not coordinate:
            geo_info = event.get("geo_address_info") or {}
            coordinate = geo_info.get("coordinate") or geo_info.get("coordinates")
        
        if not coordinate:
            return None, None
        
        # Handle dict format
        if isinstance(coordinate, dict):
            lat = coordinate.get("lat") or coordinate.get("latitude")
            lng = coordinate.get("lng") or coordinate.get("longitude") or coordinate.get("lon")
            
            if lat is not None and lng is not None:
                try:
                    lat_str = str(float(lat))
                    lng_str = str(float(lng))
                    logger.debug(f"Extracted coordinates from dict: lat={lat_str}, lng={lng_str}")
                    return lat_str, lng_str
                except (ValueError, TypeError) as e:
                    logger.warning(f"Failed to convert coordinates to float: lat={lat}, lng={lng}, error={e}")
        
        # Handle array format: [lat, lng] or [lng, lat]
        elif isinstance(coordinate, (list, tuple)) and len(coordinate) >= 2:
            try:
                val1, val2 = float(coordinate[0]), float(coordinate[1])
                if -90 <= val1 <= 90 and -180 <= val2 <= 180:
                    # Likely [lat, lng]
                    return str(val1), str(val2)
                elif -90 <= val2 <= 90 and -180 <= val1 <= 180:
                    # Likely [lng, lat] (GeoJSON format)
                    return str(val2), str(val1)
            except (ValueError, TypeError, IndexError) as e:
                logger.warning(f"Failed to parse coordinate array: {coordinate}, error={e}")
        
        return None, None

    @staticmethod
    def _format_location(entry: CalendarEntry) -> str:
        """Format location string from CalendarEntry."""
        if not entry.event:
            return "Unspecified"
        
        event = entry.event
        location_type = event.location_type
        
        if location_type and location_type.lower() == "online":
            return "remote"
        
        geo = event.geo_address_info
        if not geo:
            return location_type or "Unspecified"
        
        parts = [
            geo.city or geo.city_state,
            geo.address,
            geo.sublocality,
            geo.region,
            geo.country,
        ]
        joined = ", ".join([p for p in parts if p])
        return joined or (location_type or "Unspecified")

    @staticmethod
    def _extract_hosts(entry: CalendarEntry) -> list[str]:
        """Extract host names from CalendarEntry."""
        if not entry.hosts:
            return []
        return [host.name for host in entry.hosts if host.name]

    @staticmethod
    def _format_price(ticket_info) -> str:
        """Format price string from ticket info."""
        if not ticket_info:
            return ""
        
        if ticket_info.is_free or not ticket_info.price:
            return "Free"
        
        price_cents = ticket_info.price.cents
        max_price_cents = ticket_info.max_price.cents if ticket_info.max_price else None
        
        if price_cents is None:
            return "Free"
        
        # Convert cents to dollars
        price = price_cents / 100
        if max_price_cents and max_price_cents != price_cents:
            max_price = max_price_cents / 100
            return f"${price:.2f} - ${max_price:.2f}"
        
        return f"${price:.2f}"

    @staticmethod
    def _build_description(entry: CalendarEntry, location: str, start_dt: Optional[UTCDateTime], end_dt: Optional[UTCDateTime]) -> str:
        """Build description string from CalendarEntry."""
        if not entry.event:
            return "Luma Event"
        
        event = entry.event
        parts: list[str] = []
        
        if event.event_type:
            parts.append(f"Type: {event.event_type}")
        
        if start_dt:
            parts.append(f"Starts: {start_dt.isoformat()}")
        if end_dt:
            parts.append(f"Ends: {end_dt.isoformat()}")
        
        if location:
            parts.append(f"Location: {location}")
        
        price_str = LumaCalendarMapper._format_price(entry.ticket_info)
        if price_str:
            parts.append(f"Price: {price_str}")
        
        if entry.calendar and entry.calendar.name:
            parts.append(f"Calendar: {entry.calendar.name}")
        
        if event.visibility:
            parts.append(f"Visibility: {event.visibility}")
        
        return ". ".join(parts)

    @classmethod
    def map_entry_to_opportunity(cls, entry: CalendarEntry) -> OpportunityDict:
        """Convert a CalendarEntry model to opportunity dictionary.
        
        This is the main mapping method. Lat/long extraction happens here,
        ensuring it's never delegated to AI agent.
        
        Args:
            entry: CalendarEntry Pydantic model
            
        Returns:
            Dictionary suitable for Opportunity processor
        """
        if not entry.event:
            logger.warning("Entry has no event data")
            return {
                "title": "Luma Event",
                "description": "No event data available",
                "platform_name": "luma",
                "opportunity_type": "events",
                "know_more_link": None,
                "location": "Unspecified",
            }
        
        event = entry.event
        calendar = entry.calendar or Calendar()
        ticket_info = entry.ticket_info
        
        start_dt = cls._parse_datetime(event.start_at)
        end_dt = cls._parse_datetime(event.end_at)
        
        location = cls._format_location(entry)
        
        # Build know_more_link
        url_slug = event.url
        know_more_link = None
        if url_slug:
            if url_slug.startswith("http"):
                know_more_link = url_slug
            else:
                know_more_link = f"https://lu.ma/{url_slug}"
        
        platform_id = event.api_id or entry.api_id
        
        # Get company logo
        company_logo = None
        if calendar and calendar.avatar_url:
            company_logo = calendar.avatar_url
        elif entry.hosts and entry.hosts[0] and entry.hosts[0].avatar_url:
            company_logo = entry.hosts[0].avatar_url
        
        description = cls._build_description(entry, location, start_dt, end_dt)
        
        return {
            "title": event.name or "Luma Event",
            "description": description,
            "platform_name": "luma",
            "platform_id": platform_id,
            "platform_raw": entry.model_dump() if hasattr(entry, 'model_dump') else entry.dict(),
            "deadline": end_dt or start_dt,
            "company_logo": company_logo,
            "start_time": start_dt,
            "end_time": end_dt,
            "timezone": event.timezone or (calendar.timezone if calendar else None),
            "location": location,
            "geo": event.coordinate.model_dump() if event.coordinate else {},
            "hosts": cls._extract_hosts(entry),
            "know_more_link": know_more_link,
            "opportunity_type": "events",
            "calendar_id": entry.calendar_api_id or event.calendar_api_id,
            "visibility": event.visibility or (calendar.access_level if calendar else None),
            "waitlist_enabled": event.waitlist_enabled or entry.waitlist_active,
            "approval_required": ticket_info.require_approval if ticket_info else None,
            "is_free": ticket_info.is_free if ticket_info else None,
            "price": ticket_info.price.cents / 100 if ticket_info and ticket_info.price and hasattr(ticket_info.price, 'cents') and ticket_info.price.cents else None,
            "max_price": ticket_info.max_price.cents / 100 if ticket_info and ticket_info.max_price and hasattr(ticket_info.max_price, 'cents') and ticket_info.max_price.cents else None,
            "spots_remaining": ticket_info.spots_remaining if ticket_info else None,
            "is_sold_out": ticket_info.is_sold_out if ticket_info else None,
        }

    @classmethod
    def map_dict_to_opportunity(cls, entry_dict: dict) -> OpportunityDict:
        """Convert a raw dictionary entry to opportunity dictionary.
        
        Fallback method for when Pydantic models aren't available.
        Still extracts lat/long from the dict, not from AI agent.
        
        Args:
            entry_dict: Raw dictionary from API response
            
        Returns:
            Dictionary suitable for Opportunity processor
        """
        event = entry_dict.get("event", {}) or {}
        calendar = entry_dict.get("calendar", {}) or {}
        ticket_info = entry_dict.get("ticket_info", {}) or {}
        hosts = entry_dict.get("hosts", []) or []
        
        start_dt = cls._parse_datetime(event.get("start_at"))
        end_dt = cls._parse_datetime(event.get("end_at"))
        
        # Format location
        location_type = event.get("location_type")
        if location_type and location_type.lower() == "online":
            location = "remote"
        else:
            geo = event.get("geo_address_info") or {}
            parts = [
                geo.get("city") or geo.get("city_state"),
                geo.get("address"),
                geo.get("sublocality"),
                geo.get("region"),
                geo.get("country"),
            ]
            location = ", ".join([p for p in parts if p]) or (location_type or "Unspecified")
        
        url_slug = event.get("url")
        know_more_link = f"https://lu.ma/{url_slug}" if url_slug and not url_slug.startswith("https://") else url_slug if url_slug else None
        
        platform_id = event.get("api_id") or entry_dict.get("api_id")
        company_logo = calendar.get("avatar_url") or (hosts[0].get("avatar_url") if hosts else None)
        
        # Build description
        parts = []
        if event.get("event_type"):
            parts.append(f"Type: {event['event_type']}")
        if start_dt:
            parts.append(f"Starts: {start_dt.isoformat()}")
        if end_dt:
            parts.append(f"Ends: {end_dt.isoformat()}")
        if location:
            parts.append(f"Location: {location}")
        
        price_str = ""
        if ticket_info and isinstance(ticket_info, dict):
            is_free = ticket_info.get("is_free")
            price = ticket_info.get("price")
            if is_free or not price:
                price_str = "Free"
            else:
                price_cents = price.get("cents") if isinstance(price, dict) else None
                if price_cents:
                    price_str = f"${price_cents / 100:.2f}"
        
        if price_str:
            parts.append(f"Price: {price_str}")
        if calendar.get("name"):
            parts.append(f"Calendar: {calendar['name']}")
        if event.get("visibility"):
            parts.append(f"Visibility: {event['visibility']}")
        
        description = ". ".join(parts)
        
        return {
            "title": event.get("name") or "Luma Event",
            "description": description,
            "platform_name": "luma",
            "platform_id": platform_id,
            "platform_raw": entry_dict,
            "deadline": end_dt or start_dt,
            "company_logo": company_logo,
            "start_time": start_dt,
            "end_time": end_dt,
            "timezone": event.get("timezone") or calendar.get("timezone"),
            "location": location,
            "geo": event.get("coordinate") or entry_dict.get("coordinate") or {},
            "hosts": [h.get("name") for h in hosts if isinstance(h, dict) and h.get("name")],
            "know_more_link": know_more_link,
            "opportunity_type": "events",
            "calendar_id": entry_dict.get("calendar_api_id") or event.get("calendar_api_id"),
            "visibility": event.get("visibility") or calendar.get("access_level"),
            "waitlist_enabled": event.get("waitlist_enabled") or entry_dict.get("waitlist_active"),
            "approval_required": ticket_info.get("require_approval") if ticket_info and isinstance(ticket_info, dict) else None,
            "is_free": ticket_info.get("is_free") if ticket_info and isinstance(ticket_info, dict) else None,
            "price": ticket_info.get("price", {}).get("cents") / 100 if ticket_info and isinstance(ticket_info, dict) and ticket_info.get("price") and isinstance(ticket_info.get("price"), dict) and ticket_info.get("price", {}).get("cents") else None,
            "max_price": ticket_info.get("max_price", {}).get("cents") / 100 if ticket_info and isinstance(ticket_info, dict) and ticket_info.get("max_price") and isinstance(ticket_info.get("max_price"), dict) and ticket_info.get("max_price", {}).get("cents") else None,
            "spots_remaining": ticket_info.get("spots_remaining") if ticket_info and isinstance(ticket_info, dict) else None,
            "is_sold_out": ticket_info.get("is_sold_out") if ticket_info and isinstance(ticket_info, dict) else None,
        }
