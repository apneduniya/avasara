"""
Currency Converter Utility

Provides async currency conversion using the free fawazahmed0/currency-api.
Supports both fiat currencies (USD, INR, EUR, etc.) and cryptocurrencies (USDC, SOL, BTC, etc.).

Features:
- Async API calls using httpx
- In-memory caching with 24-hour TTL (API updates daily)
- Automatic fallback between primary and backup CDN
- Support for 200+ currencies (fiat + crypto)
- Class-level registry: aliases (USDG→USDC) and custom rates for non-API currencies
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
    
    Uses the free fawazahmed0/currency-api. Extensible via class-level registry:
    - register_alias(): USDG → USDC (uses canonical currency's rates)
    - register_custom_rate(): For currencies not in the API
    
    Configure once at app startup; all instances use the same registry.
    """
    
    _cache: Dict[str, Dict] = {}
    _aliases: Dict[str, str] = {}
    _custom_rates: Dict[str, Dict[str, float]] = {}
    cache_ttl: int = config.CURRENCY_CACHE_TTL
    
    @classmethod
    def register_alias(cls, alias: str, canonical: str) -> None:
        """Register alias → canonical (e.g. usdg → usdc). Alias uses canonical's rates."""
        a, c = alias.lower().strip(), canonical.lower().strip()
        cls._aliases[a] = c
        logger.debug(f"Registered currency alias: {a} → {c}")
    
    @classmethod
    def register_custom_rate(cls, base: str, target: str, rate: float) -> None:
        """Register a fixed rate for currencies not in the API."""
        b, t = base.lower().strip(), target.lower().strip()
        cls._custom_rates.setdefault(b, {})[t] = rate
        logger.debug(f"Registered custom rate: 1 {b} = {rate} {t}")
    
    def __init__(self):
        """Initialize the converter."""
        self.primary_url = config.CURRENCY_API_PRIMARY_URL
        self.fallback_url = config.CURRENCY_API_FALLBACK_URL
        self.timeout = config.CURRENCY_API_TIMEOUT
    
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
        # Normalize and resolve aliases
        from_curr = from_currency.lower().strip()
        to_curr = to_currency.lower().strip()
        from_canonical = self._resolve(from_curr)
        to_canonical = self._resolve(to_curr)
        
        # Same currency - no conversion needed (includes alias→canonical, e.g. USDG→USDC)
        if from_canonical == to_canonical:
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
    
    def _resolve(self, currency: str) -> str:
        """Resolve alias to canonical currency (follows chain)."""
        curr = currency
        seen = set()
        while curr in CurrencyConverter._aliases:
            if curr in seen:
                raise ValueError(f"Alias cycle detected for {currency}")
            seen.add(curr)
            curr = CurrencyConverter._aliases[curr]
        return curr
    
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
        from_canonical = self._resolve(from_currency)
        to_canonical = self._resolve(to_currency)
        
        # Check custom rates first (for currencies not in API)
        if from_canonical in CurrencyConverter._custom_rates:
            rates = CurrencyConverter._custom_rates[from_canonical]
            if to_canonical in rates:
                return rates[to_canonical]
        
        # Fetch all rates for the base currency (from cache or API)
        rates = await self._fetch_rates(from_canonical)
        
        # Look up the target currency rate
        if to_canonical not in rates:
            raise ValueError(
                f"Currency '{to_canonical.upper()}' not found in exchange rates. "
                f"Make sure both currencies are supported."
            )
        
        rate = rates[to_canonical]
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


# Register aliases/custom rates on first import
CurrencyConverter.register_alias("usdg", "usdc")  # USDG tracks USDC 1:1
