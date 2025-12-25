"""
Cache service for stats endpoint (example for future use).

Handles caching of statistics data.
"""

from typing import Optional, Dict

from app.service.cache.base import BaseCacheService
from app.service.cache.key_builder import CacheKeyBuilder
from app.service.cache.types import CacheType
from app.config.settings import config


class StatsCacheService(BaseCacheService):
    """
    Cache service for statistics data.
    
    Cache key pattern: stats:{currency}:v1
    
    Example implementation showing how to extend BaseCacheService
    for other cache types.
    """
    
    def __init__(self):
        super().__init__(
            cache_type=CacheType.STATS,
            default_ttl=config.REDIS_STATS_TTL,
            version=config.REDIS_DEFAULT_VERSION
        )
    
    def get_cache_key(self, currency: str) -> str:
        """
        Build cache key for currency-specific stats.
        
        Args:
            currency: Currency code (e.g., "usd", "inr")
            
        Returns:
            Cache key string
        """
        return CacheKeyBuilder.build_key(
            CacheType.STATS,
            currency.lower(),
            version=self.version
        )
    
    async def get_cached(self, currency: str) -> Optional[Dict]:
        """
        Get cached stats for currency.
        
        Args:
            currency: Currency code
            
        Returns:
            Cached stats dict or None if not found
        """
        key = self.get_cache_key(currency)
        return await super().get_cached(key)
    
    async def set_cached(self, currency: str, data: Dict) -> None:
        """
        Cache stats for currency.
        
        Args:
            currency: Currency code
            data: Stats data dict to cache
        """
        key = self.get_cache_key(currency)
        await super().set_cached(key, data, ttl=self.default_ttl)
    
    async def invalidate_cache(self, currency: str) -> None:
        """
        Invalidate cached stats for currency.
        
        Args:
            currency: Currency code
        """
        key = self.get_cache_key(currency)
        await super().invalidate_cache(key)

