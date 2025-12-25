"""
Country to Currency Mapping Utility

Maps country names/codes to their primary currency for setting user preferences.
"""

from typing import Optional
from app.core.logging import logger

# Mapping of country names (case-insensitive) to currency codes
COUNTRY_TO_CURRENCY = {
    # Major countries
    "india": "INR",
    "united states": "USD",
    "usa": "USD",
    "us": "USD",
    "united kingdom": "GBP",
    "uk": "GBP",
    "canada": "CAD",
    "australia": "AUD",
    "new zealand": "NZD",
    "japan": "JPY",
    "china": "CNY",
    "south korea": "KRW",
    "singapore": "SGD",
    "hong kong": "HKD",
    "switzerland": "CHF",
    "sweden": "SEK",
    "norway": "NOK",
    "denmark": "DKK",
    "south africa": "ZAR",
    "united arab emirates": "AED",
    "uae": "AED",
    "saudi arabia": "SAR",
    "thailand": "THB",
    "indonesia": "IDR",
    "malaysia": "MYR",
    "philippines": "PHP",
    "vietnam": "VND",
    "poland": "PLN",
    "turkey": "TRY",
    "czech republic": "CZK",
    "hungary": "HUF",
    "israel": "ILS",
    "chile": "CLP",
    "brazil": "BRL",
    "mexico": "MXN",
    # European Union countries (use EUR)
    "germany": "EUR",
    "france": "EUR",
    "italy": "EUR",
    "spain": "EUR",
    "netherlands": "EUR",
    "belgium": "EUR",
    "austria": "EUR",
    "portugal": "EUR",
    "greece": "EUR",
    "ireland": "EUR",
    "finland": "EUR",
    "poland": "PLN",  # Poland uses PLN, not EUR
    # Add more as needed
}

# ISO country code to currency mapping (2-letter codes)
ISO_COUNTRY_TO_CURRENCY = {
    "IN": "INR",
    "US": "USD",
    "GB": "GBP",
    "CA": "CAD",
    "AU": "AUD",
    "NZ": "NZD",
    "JP": "JPY",
    "CN": "CNY",
    "KR": "KRW",
    "SG": "SGD",
    "HK": "HKD",
    "CH": "CHF",
    "SE": "SEK",
    "NO": "NOK",
    "DK": "DKK",
    "ZA": "ZAR",
    "AE": "AED",
    "SA": "SAR",
    "TH": "THB",
    "ID": "IDR",
    "MY": "MYR",
    "PH": "PHP",
    "VN": "VND",
    "PL": "PLN",
    "TR": "TRY",
    "CZ": "CZK",
    "HU": "HUF",
    "IL": "ILS",
    "CL": "CLP",
    "BR": "BRL",
    "MX": "MXN",
    # EU countries
    "DE": "EUR",
    "FR": "EUR",
    "IT": "EUR",
    "ES": "EUR",
    "NL": "EUR",
    "BE": "EUR",
    "AT": "EUR",
    "PT": "EUR",
    "GR": "EUR",
    "IE": "EUR",
    "FI": "EUR",
}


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

