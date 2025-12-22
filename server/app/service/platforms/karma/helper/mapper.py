import datetime
import typing as t

from app.core.logging import logger

OpportunityDict = t.Dict[str, t.Any]


def _parse_datetime(value: t.Optional[str]) -> t.Optional[datetime.datetime]:
    """Parse ISO datetime string with timezone support"""
    if not value:
        return None
    try:
        cleaned = value.replace("Z", "+00:00") if isinstance(value, str) else value
        return datetime.datetime.fromisoformat(cleaned)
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
    
    # Add direct categories
    if metadata.get("categories"):
        categories.update(metadata["categories"])
    
    # Add ecosystems
    if metadata.get("ecosystems"):
        categories.update(metadata["ecosystems"])
    
    # Add networks
    if metadata.get("networks"):
        categories.update(metadata["networks"])
    
    # Add grant types
    if metadata.get("grantTypes"):
        categories.update(metadata["grantTypes"])
    
    return list(categories)


def _build_description(program: dict) -> str:
    """Build a comprehensive description from program data"""
    metadata = program.get("metadata", {})
    parts: list[str] = []
    
    # Primary description
    description = metadata.get("description") or metadata.get("shortDescription", "")
    if description:
        parts.append(description)
    
    # Communities
    communities = program.get("communities", [])
    if communities:
        community_names = [c.get("name") for c in communities if c.get("name")]
        if community_names:
            parts.append(f"\n\nCommunities: {', '.join(community_names)}")
    
    # Organizations
    orgs = _extract_organizations(metadata)
    if orgs:
        parts.append(f"Organizations: {', '.join(orgs)}")
    
    # Budget information
    program_budget = metadata.get("programBudget")
    if program_budget and program_budget > 0:
        parts.append(f"Program Budget: ${program_budget:,.0f}")
    
    min_grant = metadata.get("minGrantSize")
    max_grant = metadata.get("maxGrantSize")
    if min_grant or max_grant:
        if min_grant and max_grant and min_grant > 0 and max_grant > 0:
            parts.append(f"Grant Range: ${min_grant:,.0f} - ${max_grant:,.0f}")
        elif min_grant and min_grant > 0:
            parts.append(f"Min Grant: ${min_grant:,.0f}")
        elif max_grant and max_grant > 0:
            parts.append(f"Max Grant: ${max_grant:,.0f}")
    
    # Grant statistics
    grants_to_date = metadata.get("grantsToDate")
    if grants_to_date and int(grants_to_date) > 0:
        parts.append(f"Grants Awarded: {grants_to_date}")
    
    amount_distributed = metadata.get("amountDistributedToDate")
    # Handle both string and numeric zero
    if amount_distributed:
        try:
            if float(str(amount_distributed).replace(",", "")) > 0:
                parts.append(f"Amount Distributed: ${amount_distributed}")
        except (ValueError, TypeError):
            logger.debug(f"Could not parse amount_distributed: {amount_distributed}")
    
    # Social links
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
    
    # Priority: grantsSite > orgWebsite > website > twitter
    return (
        social_links.get("grantsSite") or
        social_links.get("orgWebsite") or
        social_links.get("website") or
        social_links.get("twitter") or
        f"https://gap.karmahq.xyz/programs/{program.get('programId', '')}"
    )


def _determine_reward_amount(metadata: dict) -> t.Optional[float]:
    """Determine the representative reward amount for the grant"""
    max_grant = metadata.get("maxGrantSize")
    min_grant = metadata.get("minGrantSize")
    program_budget = metadata.get("programBudget")
    
    # Priority: max grant > min grant > program budget
    if max_grant and max_grant > 0:
        return float(max_grant)
    if min_grant and min_grant > 0:
        return float(min_grant)
    if program_budget and program_budget > 0:
        return float(program_budget)
    
    return None


def _get_location(program: dict) -> str:
    """Determine location based on communities and metadata"""
    metadata = program.get("metadata", {})
    communities = program.get("communities", [])
    
    # Check if it's blockchain/crypto related (typically remote)
    ecosystems = metadata.get("ecosystems", [])
    networks = metadata.get("networks", [])
    
    if ecosystems or networks:
        return "Remote"
    
    # Check communities for location hints
    if communities:
        community_names = [c.get("name", "").lower() for c in communities]
        # If community has specific region, could extract it
        # For now, assume remote for blockchain grants
        return "Remote"
    
    return "Remote"


def map_karma_grant_to_opportunity(program: dict) -> OpportunityDict:
    """
    Convert a KarmaHQ grant program into an opportunity dict.
    
    Args:
        program: Raw grant program data from KarmaHQ API
        
    Returns:
        Dictionary formatted for OpportunityProcessor
    """
    metadata = program.get("metadata", {})
    communities = program.get("communities", []) or []
    
    start_dt = _parse_datetime(metadata.get("startsAt"))
    end_dt = _parse_datetime(metadata.get("endsAt"))
    
    # Use endsAt as deadline, fallback to a reasonable default
    deadline = end_dt
    if not deadline:
        # If no end date, set deadline to 3 months from now
        deadline = datetime.datetime.now(datetime.UTC) + datetime.timedelta(days=90)
    
    title = metadata.get("title") or program.get("name", "Grant Program")
    description = _build_description(program)
    know_more_link = _get_know_more_link(program)
    platform_id = program.get("programId")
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
