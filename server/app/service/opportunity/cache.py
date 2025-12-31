"""
Cache service for /for-you endpoint.

Handles caching of personalized opportunity recommendations.
"""

from typing import Optional

from app.service.cache.base import BaseCacheService
from app.service.cache.key_builder import CacheKeyBuilder
from app.service.cache.types import CacheType
from app.models.core.pageable import PageResponseSchema
from app.schemas.opportunity import OpportunitySchema
from app.config.settings import config
from app.core.logging import logger


class ForYouCacheService(BaseCacheService):
    """
    Cache service for personalized opportunities (for-you endpoint).
    
    Cache key pattern: for_you:{user_id}:v1
    """
    
    def __init__(self):
        super().__init__(
            cache_type=CacheType.FOR_YOU,
            default_ttl=config.REDIS_FOR_YOU_TTL,
            version=config.REDIS_DEFAULT_VERSION
        )
    
    def get_cache_key(self, user_id: str) -> str:
        """
        Build cache key for user's personalized opportunities.
        
        Args:
            user_id: User ID
            
        Returns:
            Cache key string
        """
        return CacheKeyBuilder.build_key(
            CacheType.FOR_YOU,
            user_id,
            version=self.version
        )
    
    async def get_cached(self, user_id: str) -> Optional[PageResponseSchema[OpportunitySchema]]:
        """
        Get cached opportunities for user.
        
        Args:
            user_id: User ID
            
        Returns:
            Cached PageResponseSchema or None if not found
        """
        key = self.get_cache_key(user_id)
        cached_data = await super().get_cached(key)
        
        if cached_data is None:
            return None
        
        try:
            # Deserialize to PageResponseSchema
            return PageResponseSchema[OpportunitySchema](**cached_data)
        except Exception as e:
            logger.warning(
                f"Error deserializing cached for-you data for user {user_id}: {e}",
                exc_info=False
            )
            return None
    
    async def set_cached(
        self,
        user_id: str,
        data: PageResponseSchema[OpportunitySchema]
    ) -> None:
        """
        Cache opportunities for user.
        
        Args:
            user_id: User ID
            data: PageResponseSchema to cache
        """
        key = self.get_cache_key(user_id)
        
        # Convert to dict for JSON serialization
        data_dict = data.model_dump()
        
        await super().set_cached(key, data_dict, ttl=self.default_ttl)
    
    async def invalidate_cache(self, user_id: str) -> None:
        """
        Invalidate cached opportunities for user.
        
        Args:
            user_id: User ID
        """
        key = self.get_cache_key(user_id)
        await super().invalidate_cache(key)
    
    async def get_cache_age(self, user_id: str) -> Optional[int]:
        """
        Get remaining TTL (age) of cached opportunities for user.
        
        Args:
            user_id: User ID
            
        Returns:
            Remaining TTL in seconds, None if cache doesn't exist
        """
        key = self.get_cache_key(user_id)
        return await super().get_ttl(key)

