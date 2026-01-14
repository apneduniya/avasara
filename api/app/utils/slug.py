"""
Utility functions for generating SEO-friendly slugs.
"""

import re
import unicodedata


def generate_slug(text: str, max_length: int = 60, existing_slug: str | None = None) -> str:
    """
    Generate a SEO-friendly slug from text, ensuring uniqueness.
    
    Args:
        text: The text to convert to a slug
        max_length: Maximum length of the slug (default: 60)
        existing_slug: Existing slug to check against (for uniqueness)
        
    Returns:
        A URL-friendly slug, with numeric suffix if needed for uniqueness
        
    Examples:
        "AI Developer Job at Google" -> "ai-developer-job-at-google"
        "Grant: $10,000 for Web3 Projects" -> "grant-10000-for-web3-projects"
    """
    if not text:
        return ""
    
    # Convert to lowercase
    slug = text.lower()
    
    # Remove special characters and normalize unicode
    slug = unicodedata.normalize('NFKD', slug)
    slug = slug.encode('ascii', 'ignore').decode('ascii')
    
    # Replace spaces and special chars with hyphens
    slug = re.sub(r'[^\w\s-]', '', slug)  # Remove special chars except word chars, spaces, hyphens
    slug = re.sub(r'[-\s]+', '-', slug)  # Replace spaces and multiple hyphens with single hyphen
    
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    
    # Truncate to max_length while preserving word boundaries
    if len(slug) > max_length:
        slug = slug[:max_length].rsplit('-', 1)[0]  # Cut at last hyphen before max_length
    
    # If slug matches existing, add numeric suffix
    if existing_slug and slug == existing_slug:
        base_slug = slug
        counter = 1
        while slug == existing_slug:
            suffix = f"-{counter}"
            if len(base_slug) + len(suffix) > max_length:
                # Truncate base to fit suffix
                base_slug = base_slug[:max_length - len(suffix)]
            slug = f"{base_slug}{suffix}"
            counter += 1
    
    return slug

