import typing as t

from app.core.logging import logger


# Mapping from user-friendly type categories to actual opportunity_type values
OPPORTUNITY_TYPE_MAPPING: t.Dict[str, t.List[str]] = {
    "bounties": ["freelance"],
    "projects": ["job", "internship", "fellowship"],
    "grants": ["grant", "scholarship"],
    "events": ["events"],
}


def get_opportunity_types_for_category(category: t.Optional[str]) -> t.Optional[t.List[str]]:
    """
    Resolve a user-friendly category like 'bounties', 'projects', 'grants', 'events'
    into a list of actual opportunity_type values from the schema.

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

