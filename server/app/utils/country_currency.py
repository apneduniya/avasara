"""
Country to Currency Mapping Utility

Maps country names/codes to their primary currency for setting user preferences.
"""

from typing import Optional
from app.core.logging import logger
from app.helpers.constants import COUNTRY_TO_CURRENCY, ISO_COUNTRY_TO_CURRENCY


def get_currency_from_country(country: Optional[str]) -> str:
    """
    Get currency code from country name or code.
    
    Args:
        country: Country name (e.g., "India", "United States") or ISO code (e.g., "IN", "US")
        
    Returns:
        Currency code (e.g., "INR", "USD"). Defaults to "USD" if country not found.
    """
    if not country:
        return "USD"
    
    country_lower = country.strip().lower()
    
    # Try ISO code first (2-letter codes are common)
    if len(country_lower) == 2:
        currency = ISO_COUNTRY_TO_CURRENCY.get(country_lower.upper())
        if currency:
            logger.debug(f"Mapped country code {country_lower.upper()} to currency {currency}")
            return currency
    
    # Try country name mapping
    currency = COUNTRY_TO_CURRENCY.get(country_lower)
    if currency:
        logger.debug(f"Mapped country {country} to currency {currency}")
        return currency
    
    # Default to USD if not found
    logger.debug(f"Country {country} not found in mapping, defaulting to USD")
    return "USD"

