"""
Utility functions for generating opportunity links.
"""

from app.config.settings import config
from app.utils.slug import generate_slug


def get_custom_opportunity_link(opportunity_id: int = None, title: str = "", slug: str = "") -> str:
    """
    Generate custom opportunity link with SEO-friendly slug for frontend routing.
    
    Args:
        opportunity_id: The opportunity ID (optional, for fallback)
        title: The opportunity title (optional, used for slug generation if slug not provided)
        slug: The opportunity slug (preferred, if available)
        
    Returns:
        Custom opportunity link in format: {FRONTEND_URL}/opportunities/{slug}
        Falls back to {FRONTEND_URL}/opportunities/{id} if slug is not available
    """
    # Prefer slug if available
    if slug:
        return f"{config.FRONTEND_URL}/opportunities/{slug}"
    
    # Generate slug from title if available
    if title:
        generated_slug = generate_slug(title)
        if generated_slug:
            return f"{config.FRONTEND_URL}/opportunities/{generated_slug}"
    
    # Fallback to ID if neither slug nor title available
    if opportunity_id:
        return f"{config.FRONTEND_URL}/opportunities/{opportunity_id}"
    
    return f"{config.FRONTEND_URL}/opportunities"

