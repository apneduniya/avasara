"""
Currency Converter Utility

Provides async currency conversion using the free fawazahmed0/currency-api.
Supports both fiat currencies (USD, INR, EUR, etc.) and cryptocurrencies (USDC, SOL, BTC, etc.).

Features:
- Async API calls using httpx
- In-memory caching with 24-hour TTL (API updates daily)
- Automatic fallback between primary and backup CDN
- Support for 200+ currencies (fiat + crypto)
"""

import time
import logging
from typing import Dict, Optional
import httpx

from infra.config import config

logger = logging.getLogger(__name__)


class CurrencyConverter:
    """
    Async currency converter with caching and fallback support.
    
    Uses the free fawazahmed0/currency-api with no rate limits.
    API returns all exchange rates for a base currency in a single call.
    """
    
    _cache: Dict[str, Dict] = {}
    cache_ttl: int = config.CURRENCY_CACHE_TTL
    
    def __init__(self):
        """Initialize the converter."""
        self.primary_url = config.CURRENCY_API_PRIMARY_URL
        self.fallback_url = config.CURRENCY_API_FALLBACK_URL
        self.timeout = config.CURRENCY_API_TIMEOUT
        
        logger.debug(f"Initialized CurrencyConverter with {CurrencyConverter.cache_ttl}s cache TTL")
    
    async def convert(
        self, 
        amount: float, 
        from_currency: str, 
        to_currency: str
    ) -> float:
        """
        Convert amount from one currency to another.
        
        Args:
            amount: Amount to convert
            from_currency: Source currency code (e.g., 'USD', 'USDC', 'SOL')
            to_currency: Target currency code (e.g., 'INR', 'EUR')
            
        Returns:
            Converted amount in target currency
            
        Example:
            >>> await converter.convert(750, "USDC", "INR")
            63375.0  # 750 USDC * 84.50 INR/USDC
        """
        # Normalize currency codes to lowercase (API uses lowercase)
        from_curr = from_currency.lower().strip()
        to_curr = to_currency.lower().strip()
        
        # Same currency - no conversion needed
        if from_curr == to_curr:
            logger.debug(f"Same currency conversion: {from_currency} -> {to_currency}, returning original amount")
            return amount
        
        try:
            # Get exchange rate
            rate = await self.get_exchange_rate(from_curr, to_curr)
            converted = amount * rate
            
            logger.info(f"Converted {amount} {from_currency} -> {converted:.2f} {to_currency} (rate: {rate})")
            return converted
            
        except Exception as e:
            logger.error(f"Currency conversion failed for {amount} {from_currency} -> {to_currency}: {e}")
            raise
    
    async def get_exchange_rate(
        self, 
        from_currency: str, 
        to_currency: str
    ) -> float:
        """
        Get exchange rate between two currencies.
        
        Args:
            from_currency: Source currency code (lowercase)
            to_currency: Target currency code (lowercase)
            
        Returns:
            Exchange rate (how much 1 unit of from_currency equals in to_currency)
            
        Raises:
            ValueError: If currency is not supported
            httpx.HTTPError: If API request fails
        """
        # Fetch all rates for the base currency (from cache or API)
        rates = await self._fetch_rates(from_currency)
        
        # Look up the target currency rate
        if to_currency not in rates:
            raise ValueError(
                f"Currency '{to_currency.upper()}' not found in exchange rates. "
                f"Make sure both currencies are supported."
            )
        
        rate = rates[to_currency]
        logger.debug(f"Exchange rate: 1 {from_currency.upper()} = {rate} {to_currency.upper()}")
        return rate
    
    async def _fetch_rates(self, base_currency: str) -> Dict[str, float]:
        """
        Fetch all exchange rates for a base currency (with caching).
        
        Args:
            base_currency: Base currency code (lowercase)
            
        Returns:
            Dictionary of {currency_code: rate}
        """
        # Check cache first
        if base_currency in CurrencyConverter._cache:
            cached_data = CurrencyConverter._cache[base_currency]
            age = time.time() - cached_data['timestamp']
            
            if age < CurrencyConverter.cache_ttl:
                logger.debug(f"Cache HIT for {base_currency} (age: {age:.0f}s / {CurrencyConverter.cache_ttl}s)")
                return cached_data['rates']
            else:
                logger.debug(f"Cache EXPIRED for {base_currency} (age: {age:.0f}s)")
        
        # Cache miss or expired - fetch from API
        logger.debug(f"Cache MISS for {base_currency}, fetching from API")
        
        # Construct API URLs
        primary_url = f"{self.primary_url}/{base_currency}.min.json"
        fallback_url = f"{self.fallback_url}/{base_currency}.min.json"
        
        # Fetch with fallback
        data = await self._fetch_with_fallback(primary_url, fallback_url)
        
        # Extract rates from response
        # Response format: {"date": "2024-12-14", "usd": {"inr": 84.50, "eur": 0.95, ...}}
        if base_currency not in data:
            raise ValueError(f"Invalid API response: base currency '{base_currency}' not found in response")
        
        rates = data[base_currency]
        
        # Store in cache
        CurrencyConverter._cache[base_currency] = {
            'rates': rates,
            'timestamp': time.time()
        }
        
        logger.info(f"Cached {len(rates)} exchange rates for {base_currency}")
        return rates
    
    async def _fetch_with_fallback(
        self, 
        primary_url: str, 
        fallback_url: str
    ) -> dict:
        """
        Fetch data from primary URL, fallback to secondary if primary fails.
        
        Args:
            primary_url: Primary CDN URL
            fallback_url: Fallback CDN URL
            
        Returns:
            Parsed JSON response
            
        Raises:
            httpx.HTTPError: If both primary and fallback fail
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # Try primary CDN
            try:
                logger.debug(f"Fetching from primary CDN: {primary_url}")
                response = await client.get(primary_url)
                response.raise_for_status()
                data = response.json()
                logger.debug("Successfully fetched from primary CDN")
                return data
                
            except Exception as primary_error:
                logger.warning(f"Primary CDN failed: {primary_error}, trying fallback")
                
                # Try fallback CDN
                try:
                    logger.debug(f"Fetching from fallback CDN: {fallback_url}")
                    response = await client.get(fallback_url)
                    response.raise_for_status()
                    data = response.json()
                    logger.info("Successfully fetched from fallback CDN")
                    return data
                    
                except Exception as fallback_error:
                    logger.error(f"Both CDNs failed. Primary: {primary_error}, Fallback: {fallback_error}")
                    raise httpx.HTTPError(
                        f"Failed to fetch currency rates. Primary: {primary_error}, Fallback: {fallback_error}"
                    )
    
    def clear_cache(self):
        """Clear all cached exchange rates."""
        CurrencyConverter._cache.clear()
        logger.info("Currency converter cache cleared")
