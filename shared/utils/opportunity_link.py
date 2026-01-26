"""
Utility functions for generating opportunity links.
"""

from infra.config import config
from shared.utils.slug import generate_slug


def get_custom_opportunity_link(
    opportunity_id: int | None = None,
    title: str | None = None,
    slug: str | None = None,
    tracking_params: dict[str, str] | None = None
) -> str:
    """
    Generate custom opportunity link with SEO-friendly slug and tracking parameters.

    Args:
        opportunity_id: The opportunity ID (optional, for fallback)
        title: The opportunity title (optional, used for slug generation if slug not provided)
        slug: The opportunity slug (preferred, if available)
        tracking_params: Optional dict of tracking parameters to append as query params

    Returns:
        Custom opportunity link in format: {FRONTEND_URL}/opportunities/{slug}
        Falls back to {FRONTEND_URL}/opportunities/{id} if slug is not available
        Includes tracking parameters as query string if provided
    """
    # Generate base URL
    base_url = ""

    # Prefer slug if available
    if slug:
        base_url = f"{config.FRONTEND_URL}/opportunities/{slug}"
    # Generate slug from title if available
    elif title:
        generated_slug = generate_slug(title)
        if generated_slug:
            base_url = f"{config.FRONTEND_URL}/opportunities/{generated_slug}"
    # Fallback to ID if neither slug nor title available
    elif opportunity_id:
        base_url = f"{config.FRONTEND_URL}/opportunities/{opportunity_id}"
    else:
        base_url = f"{config.FRONTEND_URL}/opportunities"

    # Add tracking parameters if provided
    if tracking_params:
        query_params = []
        for key, value in tracking_params.items():
            # URL encode the value
            from urllib.parse import quote
            encoded_value = quote(str(value))
            query_params.append(f"{key}={encoded_value}")

        if query_params:
            base_url += "?" + "&".join(query_params)

    return base_url