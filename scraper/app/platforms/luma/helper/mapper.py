import typing as t

from app.core.logging import logger
from shared.constants.timestamp import UTCDateTime, parse_iso

OpportunityDict = t.Dict[str, t.Any]


def _parse_datetime(value: t.Optional[str]) -> t.Optional[UTCDateTime]:
    if not value:
        return None
    try:
        cleaned = value.replace("Z", "+00:00") if isinstance(value, str) else value
        return parse_iso(cleaned)
    except Exception as exc:
        logger.warning(f"Unable to parse datetime: {value} ({exc})")
        return None


def _format_location(event: dict) -> str:
    location_type = (event or {}).get("location_type")
    if location_type and location_type.lower() == "online":
        return "remote"

    geo = (event or {}).get("geo_address_info") or {}
    parts = [
        geo.get("city") or geo.get("city_state"),
        geo.get("address"),
        geo.get("sublocality"),
        geo.get("region"),
        geo.get("country"),
    ]
    joined = ", ".join([p for p in parts if p])
    return joined or (location_type or "Unspecified")


def _extract_hosts(hosts: list) -> list:
    if not hosts:
        return []
    names = [h.get("name") for h in hosts if isinstance(h, dict) and h.get("name")]
    return names


def _format_price(ticket_info: dict) -> str:
    if not ticket_info:
        return ""
    is_free = ticket_info.get("is_free")
    price = ticket_info.get("price")
    max_price = ticket_info.get("max_price")

    if is_free or price is None:
        return "Free"

    if max_price and max_price != price:
        return f"{price} - {max_price}"
    return str(price)


def _build_description(
    event: dict,
    calendar: dict,
    ticket_info: dict,
    location: str,
    start_dt: t.Optional[UTCDateTime],
    end_dt: t.Optional[UTCDateTime],
) -> str:
    parts: list[str] = []

    if event.get("event_type"):
        parts.append(f"Type: {event['event_type']}")

    if start_dt:
        parts.append(f"Starts: {start_dt.isoformat()}")
    if end_dt:
        parts.append(f"Ends: {end_dt.isoformat()}")

    if location:
        parts.append(f"Location: {location}")

    price_str = _format_price(ticket_info)
    if price_str:
        parts.append(f"Price: {price_str}")

    if calendar.get("name"):
        parts.append(f"Calendar: {calendar['name']}")

    if event.get("visibility"):
        parts.append(f"Visibility: {event['visibility']}")

    return ". ".join(parts)


def map_luma_calendar_entry_to_opportunity(entry: dict) -> OpportunityDict:
    """Convert a Luma calendar entry payload into a dict suitable for the Opportunity processor."""
    event = entry.get("event", {}) or {}
    calendar = entry.get("calendar", {}) or {}
    ticket_info = entry.get("ticket_info", {}) or {}
    hosts = entry.get("hosts", []) or []

    start_dt = _parse_datetime(event.get("start_at"))
    end_dt = _parse_datetime(event.get("end_at"))

    location = _format_location(event)

    url_slug: str | None = event.get("url")
    know_more_link = f"https://lu.ma/{url_slug}" if url_slug and not url_slug.startswith("https://") else url_slug if url_slug else None

    platform_id = event.get("api_id") or entry.get("api_id")

    company_logo = calendar.get("avatar_url") or (hosts[0].get("avatar_url") if hosts else None)

    description = _build_description(
        event=event,
        calendar=calendar,
        ticket_info=ticket_info,
        location=location,
        start_dt=start_dt,
        end_dt=end_dt,
    )

    return {
        "title": event.get("name") or "Luma Event",
        "description": description,
        "platform_name": "luma",
        "platform_id": platform_id,
        "platform_raw": entry,
        "deadline": end_dt or start_dt,
        "company_logo": company_logo,
        "start_time": start_dt,
        "end_time": end_dt,
        "timezone": event.get("timezone") or calendar.get("timezone"),
        "location": location,
        "geo": (event.get("coordinate") or entry.get("coordinate") or {}),
        "hosts": _extract_hosts(entry.get("hosts", [])),
        "know_more_link": know_more_link,
        "opportunity_type": "events",
        "calendar_id": entry.get("calendar_api_id") or event.get("calendar_api_id"),
        "visibility": event.get("visibility") or calendar.get("access_level"),
        "waitlist_enabled": event.get("waitlist_enabled") or entry.get("waitlist_enabled"),
        "approval_required": ticket_info.get("require_approval"),
        "is_free": ticket_info.get("is_free"),
        "price": ticket_info.get("price"),
        "max_price": ticket_info.get("max_price"),
        "spots_remaining": ticket_info.get("spots_remaining"),
        "is_sold_out": ticket_info.get("is_sold_out"),
    }
