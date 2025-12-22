import time
from typing import Dict, Optional

from app.repository.opportunity import OpportunityRepository
from app.utils.currency_converter import CurrencyConverter
from app.utils.currency_formatter import CurrencyFormatter
from app.core.logging import logger
from app.config.settings import config


class StatsService:
    """
    Service class for managing statistics data with caching.
    
    Implements in-memory caching to avoid repeated database queries and currency conversions.
    Cache TTL is configurable via settings.
    """
    
    _cache: Dict[str, Dict] = {}
    
    # Cache TTL in seconds (configurable via settings)
    cache_ttl: int = config.STATS_CACHE_TTL
    
    def __init__(self):
        self.opportunity_repository = OpportunityRepository()
        self.currency_converter = CurrencyConverter()
        self.currency_formatter = CurrencyFormatter()
        
        logger.debug(f"Initialized StatsService with cache TTL: {StatsService.cache_ttl}s")

    async def get_public_opportunities_stats(self, currency: str = "USD") -> Dict:
        """
        Get public opportunities statistics (total value and count).
        
        Results are cached per currency to avoid repeated database queries and currency conversions.
        
        Args:
            currency: Target currency code (e.g., 'USD', 'INR', 'EUR')
            
        Returns:
            Dict with keys:
                - total_opportunity_value: Dict with 'symbol' and 'amount'
                - opportunity_listed: int
                
        Raises:
            ValueError: If currency is not supported
        """
        currency_lower = currency.lower().strip()
        logger.info(f"Getting public opportunities stats for currency: {currency_lower.upper()}")
        
        # Validate currency before processing using static method
        await CurrencyFormatter.validate_currency(currency, self.currency_converter)
        
        # Check cache first
        cached_data = self._get_from_cache(currency_lower)
        if cached_data is not None:
            logger.debug(f"Cache HIT for currency {currency_lower.upper()}")
            return cached_data
        
        # Cache miss - fetch from database and calculate
        logger.debug(f"Cache MISS for currency {currency_lower.upper()}, fetching from database")
        
        try:
            # Get count of active opportunities
            opportunity_count = await self.opportunity_repository.get_active_opportunities_count()
            logger.debug(f"Found {opportunity_count} active opportunities")
            
            # Get all opportunities with rewards
            rewards = await self.opportunity_repository.get_opportunities_with_rewards()
            logger.debug(f"Found {len(rewards)} opportunities with reward amounts")
            
            # Calculate total value by converting all rewards to target currency
            total_value = 0.0
            for reward_amount, reward_currency in rewards:
                try:
                    # Convert each reward to target currency
                    converted_amount = await self.currency_converter.convert(
                        reward_amount,
                        reward_currency.lower().strip(),
                        currency_lower
                    )
                    total_value += converted_amount
                except Exception as e:
                    logger.warning(
                        f"Failed to convert {reward_amount} {reward_currency} to {currency_lower.upper()}: {e}. "
                        f"Skipping this opportunity."
                    )
                    continue
            
            # Get currency symbol
            currency_symbol = self.currency_formatter.get_currency_symbol(currency_lower.upper())
            
            # Prepare response
            stats_data = {
                "total_opportunity_value": {
                    "symbol": currency_symbol,
                    "amount": int(round(total_value))
                },
                "opportunity_listed": opportunity_count
            }
            
            # Store in cache
            self._store_in_cache(currency_lower, stats_data)
            
            logger.info(
                f"Calculated stats - Total value: {currency_symbol}{total_value:,.2f}, "
                f"Count: {opportunity_count}"
            )
            
            return stats_data
            
        except Exception as e:
            logger.error(f"Error getting public opportunities stats: {e}", exc_info=True)
            raise

    def _get_from_cache(self, currency: str) -> Optional[Dict]:
        """
        Get cached data for a currency if it exists and is not expired.
        
        Args:
            currency: Currency code (lowercase)
            
        Returns:
            Cached data dict or None if cache miss/expired
        """
        if currency not in StatsService._cache:
            return None
        
        cached_entry = StatsService._cache[currency]
        age = time.time() - cached_entry['timestamp']
        
        if age < StatsService.cache_ttl:
            return cached_entry['data']
        else:
            logger.debug(f"Cache EXPIRED for {currency.upper()} (age: {age:.0f}s / {StatsService.cache_ttl}s)")
            # Remove expired entry
            del StatsService._cache[currency]
            return None

    def _store_in_cache(self, currency: str, data: Dict) -> None:
        """
        Store data in cache for a currency.
        
        Args:
            currency: Currency code (lowercase)
            data: Data to cache
        """
        StatsService._cache[currency] = {
            'data': data,
            'timestamp': time.time()
        }
        logger.debug(f"Cached stats for currency {currency.upper()}")

    def clear_cache(self, currency: Optional[str] = None) -> None:
        """
        Clear cache for a specific currency or all currencies.
        
        Args:
            currency: Currency code (lowercase). If None, clears all cache.
        """
        if currency:
            if currency in StatsService._cache:
                del StatsService._cache[currency]
                logger.debug(f"Cleared cache for currency {currency.upper()}")
        else:
            StatsService._cache.clear()
            logger.debug("Cleared all stats cache")
