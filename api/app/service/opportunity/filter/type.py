
from app.core.logging import logger
from shared.types.opportunity import OPPORTUNITY_TYPES


# Mapping from user-friendly type categories and aliases to actual opportunity_type values.
OPPORTUNITY_TYPE_MAPPING: dict[str, list[str]] = {
    **{opportunity_type: [opportunity_type] for opportunity_type in OPPORTUNITY_TYPES},
    "bounty": ["freelance"],
    "bounties": ["freelance"],
    "project": ["job", "internship", "fellowship"],
    "projects": ["job", "internship", "fellowship"],
    "event": ["events"],
    "grants": ["grant", "scholarship"],
    "events": ["events"],
}


def get_opportunity_types_for_category(category: str | None) -> list[str] | None:
    """
    Resolve exact opportunity types or user-friendly categories like 'bounty',
    'projects', 'grants', and 'events' into actual opportunity_type values.

    Returns None if the category is None/empty/invalid so callers can skip
    adding any type filter.
    """
    if not category:
        return None

    normalized = category.lower().strip()
    types = OPPORTUNITY_TYPE_MAPPING.get(normalized)

    if types is None:
        logger.warning(
            f"opportunity_type_filter: Unknown type category '{category}', "
            f"allowed values: {list(OPPORTUNITY_TYPE_MAPPING.keys())}. Ignoring filter."
        )
        return None

    return types
