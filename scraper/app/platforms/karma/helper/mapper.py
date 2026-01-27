import typing as t
from datetime import timedelta

from app.core.logging import logger
from shared.constants.timestamp import UTCDateTime, parse_iso, utc_now

OpportunityDict = t.Dict[str, t.Any]


def _parse_datetime(value: t.Optional[str]) -> t.Optional[UTCDateTime]:
    """Parse ISO datetime string with timezone support"""
    if not value:
        return None
    try:
        cleaned = value.replace("Z", "+00:00") if isinstance(value, str) else value
        return parse_iso(cleaned)
    except Exception as exc:
        logger.warning(f"Unable to parse datetime: {value} ({exc})")
        return None


def _extract_organizations(metadata: dict) -> list[str]:
    """Extract organization names from metadata"""
    orgs = metadata.get("organizations", [])
    if not orgs:
        return []
    return [org for org in orgs if org]


def _extract_categories(metadata: dict) -> list[str]:
    """Extract and combine categories from different fields"""
    categories = set()
    
    if metadata.get("categories"):
        categories.update(metadata["categories"])
    
    if metadata.get("ecosystems"):
        categories.update(metadata["ecosystems"])
    
    if metadata.get("networks"):
        categories.update(metadata["networks"])
    
    if metadata.get("grantTypes"):
        categories.update(metadata["grantTypes"])
    
    return list(categories)


def _safe_float(value: t.Any) -> t.Optional[float]:
    """Safely convert value to float, handling strings and None."""
    if value is None:
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def _safe_int(value: t.Any) -> t.Optional[int]:
    """Safely convert value to int, handling strings and None."""
    if value is None:
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def _build_description(program: dict) -> str:
    """Build a comprehensive description from program data"""
    metadata = program.get("metadata", {})
    parts: list[str] = []
    
    description = metadata.get("description") or metadata.get("shortDescription", "")
    if description:
        parts.append(description)
    
    communities = program.get("communities", [])
    if communities:
        community_names = [c.get("name") for c in communities if c.get("name")]
        if community_names:
            parts.append(f"\n\nCommunities: {', '.join(community_names)}")
    
    orgs = _extract_organizations(metadata)
    if orgs:
        parts.append(f"Organizations: {', '.join(orgs)}")
    
    program_budget = _safe_float(metadata.get("programBudget"))
    if program_budget and program_budget > 0:
        parts.append(f"Program Budget: ${program_budget:,.0f}")
    
    min_grant = _safe_float(metadata.get("minGrantSize"))
    max_grant = _safe_float(metadata.get("maxGrantSize"))
    if min_grant or max_grant:
        if min_grant and max_grant and min_grant > 0 and max_grant > 0:
            parts.append(f"Grant Range: ${min_grant:,.0f} - ${max_grant:,.0f}")
        elif min_grant and min_grant > 0:
            parts.append(f"Min Grant: ${min_grant:,.0f}")
        elif max_grant and max_grant > 0:
            parts.append(f"Max Grant: ${max_grant:,.0f}")
    
    grants_to_date = _safe_int(metadata.get("grantsToDate"))
    if grants_to_date and grants_to_date > 0:
        parts.append(f"Grants Awarded: {grants_to_date}")
    
    amount_distributed = metadata.get("amountDistributedToDate")
    if amount_distributed:
        parsed_amount = _safe_float(str(amount_distributed).replace(",", ""))
        if parsed_amount and parsed_amount > 0:
            parts.append(f"Amount Distributed: ${amount_distributed}")
    
    social_links = metadata.get("socialLinks", {})
    links_to_show = []
    
    if social_links.get("grantsSite"):
        links_to_show.append(f"Apply: {social_links['grantsSite']}")
    if social_links.get("twitter"):
        links_to_show.append(f"Twitter: {social_links['twitter']}")
    if social_links.get("orgWebsite"):
        links_to_show.append(f"Website: {social_links['orgWebsite']}")
    
    if links_to_show:
        parts.append("\n\n" + "\n".join(links_to_show))
    
    return "\n".join(parts)


def _get_know_more_link(program: dict) -> str:
    """Extract the best link for more information"""
    metadata = program.get("metadata", {})
    social_links = metadata.get("socialLinks", {})
    
    return (
        social_links.get("grantsSite") or
        social_links.get("orgWebsite") or
        social_links.get("website") or
        social_links.get("twitter") or
        f"https://gap.karmahq.xyz/programs/{program.get('programId', '')}"
    )


def _determine_reward_amount(metadata: dict) -> t.Optional[float]:
    """Determine the representative reward amount for the grant"""
    max_grant = _safe_float(metadata.get("maxGrantSize"))
    min_grant = _safe_float(metadata.get("minGrantSize"))
    program_budget = _safe_float(metadata.get("programBudget"))
    
    if max_grant and max_grant > 0:
        return max_grant
    if min_grant and min_grant > 0:
        return min_grant
    if program_budget and program_budget > 0:
        return program_budget
    
    return None


def _get_location(program: dict) -> str:
    """Determine location based on communities and metadata"""
    metadata = program.get("metadata", {})
    
    ecosystems = metadata.get("ecosystems", [])
    networks = metadata.get("networks", [])
    
    if ecosystems or networks:
        return "remote"
    
    return "remote"


def map_karma_grant_to_opportunity(program: dict) -> OpportunityDict:
    """
    Convert a KarmaHQ grant program into an opportunity dict.
    """
    metadata = program.get("metadata", {})
    communities = program.get("communities", []) or []
    
    start_dt = _parse_datetime(metadata.get("startsAt"))
    end_dt = _parse_datetime(metadata.get("endsAt"))
    
    deadline = end_dt
    if not deadline:
        deadline = utc_now() + timedelta(days=90)
    
    title = metadata.get("title") or program.get("name", "Grant Program")
    description = _build_description(program)
    know_more_link = _get_know_more_link(program)
    # Convert platform_id to string for database compatibility
    raw_platform_id = program.get("programId")
    platform_id = str(raw_platform_id) if raw_platform_id is not None else None
    reward_amount = _determine_reward_amount(metadata)
    categories = _extract_categories(metadata)
    location = _get_location(program)

    company_logo = None
    if communities:
        first = communities[0] or {}
        company_logo = first.get("imageUrl") or first.get("logo") or first.get("avatarUrl")
    if not company_logo:
        company_logo = metadata.get("logoImg") or metadata.get("imageUrl")
    
    return {
        "title": title,
        "description": description,
        "platform_name": "karma",
        "company_logo": company_logo,
        "platform_id": platform_id,
        "platform_raw": program,
        "deadline": deadline,
        "start_time": start_dt,
        "end_time": end_dt,
        "know_more_link": know_more_link,
        "opportunity_type": "grant",
        "location": location,
        "reward_amount": reward_amount,
        "currency": "USD",
        "metadata": {
            "program_budget": metadata.get("programBudget"),
            "min_grant_size": metadata.get("minGrantSize"),
            "max_grant_size": metadata.get("maxGrantSize"),
            "grants_to_date": metadata.get("grantsToDate"),
            "amount_distributed": metadata.get("amountDistributedToDate"),
            "chain_id": program.get("chainID"),
            "is_valid": program.get("isValid"),
            "is_on_karma": program.get("isOnKarma"),
            "organizations": _extract_organizations(metadata),
            "categories": categories,
            "platforms_used": metadata.get("platformsUsed", []),
        },
    }
