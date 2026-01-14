"""
ForYou Cache Service.

Handles Redis caching for personalized opportunity lists.
"""

import json
import logging
from typing import Optional, Any
from datetime import datetime, timezone

from infra.redis_client import get_redis_client

logger = logging.getLogger(__name__)


class ForYouCacheService:
    """
    Redis cache service for /for-you personalized opportunities.
    
    Cache key pattern: for_you:{user_id}:v1
    TTL: Configurable (default 1 hour)
    """
    
    CACHE_PREFIX = "for_you"
    CACHE_VERSION = "v1"
    DEFAULT_TTL = 3600  # 1 hour
    
    def _build_key(self, user_id: str) -> str:
        """Build cache key for user."""
        return f"{self.CACHE_PREFIX}:{user_id}:{self.CACHE_VERSION}"
    
    async def get_cached(self, user_id: str) -> Optional[dict]:
        """
        Get cached for-you data for user.
        
        Args:
            user_id: User identifier
            
        Returns:
            Cached data dict or None if not cached
        """
        try:
            redis = await get_redis_client()
            if not redis:
                return None
            
            key = self._build_key(user_id)
            data = await redis.get(key)
            
            if data:
                logger.debug(f"Cache HIT for user {user_id}")
                return json.loads(data)
            
            logger.debug(f"Cache MISS for user {user_id}")
            return None
            
        except Exception as e:
            logger.warning(f"Cache get failed for {user_id}: {e}")
            return None
    
    async def set_cached(
        self,
        user_id: str,
        data: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Cache for-you data for user.
        
        Args:
            user_id: User identifier
            data: Data to cache (will be JSON serialized)
            ttl: Time-to-live in seconds (defaults to 1 hour)
            
        Returns:
            True if cached successfully
        """
        try:
            redis = await get_redis_client()
            if not redis:
                return False
            
            key = self._build_key(user_id)
            ttl = ttl or self.DEFAULT_TTL
            
            # Handle Pydantic models
            if hasattr(data, 'model_dump'):
                serialized = json.dumps(data.model_dump(mode='json'))
            elif hasattr(data, 'dict'):
                serialized = json.dumps(data.dict())
            else:
                serialized = json.dumps(data, default=str)
            
            await redis.setex(key, ttl, serialized)
            logger.debug(f"Cached data for user {user_id} (TTL: {ttl}s)")
            return True
            
        except Exception as e:
            logger.warning(f"Cache set failed for {user_id}: {e}")
            return False
    
    async def invalidate(self, user_id: str) -> bool:
        """
        Invalidate cache for user.
        
        Args:
            user_id: User identifier
            
        Returns:
            True if invalidated successfully
        """
        try:
            redis = await get_redis_client()
            if not redis:
                return False
            
            key = self._build_key(user_id)
            await redis.delete(key)
            logger.debug(f"Cache invalidated for user {user_id}")
            return True
            
        except Exception as e:
            logger.warning(f"Cache invalidation failed for {user_id}: {e}")
            return False
    
    async def get_cache_age(self, user_id: str) -> Optional[int]:
        """
        Get age of cached data in seconds.
        
        Args:
            user_id: User identifier
            
        Returns:
            Age in seconds, or None if not cached
        """
        try:
            redis = await get_redis_client()
            if not redis:
                return None
            
            key = self._build_key(user_id)
            ttl = await redis.ttl(key)
            
            if ttl < 0:
                return None  # Key doesn't exist
            
            # Age = DEFAULT_TTL - remaining TTL
            return self.DEFAULT_TTL - ttl
            
        except Exception as e:
            logger.warning(f"Cache age check failed for {user_id}: {e}")
            return None
    
    async def should_refresh(
        self,
        user_id: str,
        threshold_seconds: int = 1800  # 30 minutes
    ) -> bool:
        """
        Check if cache should be refreshed.
        
        Args:
            user_id: User identifier
            threshold_seconds: Refresh if older than this
            
        Returns:
            True if cache is stale or missing
        """
        age = await self.get_cache_age(user_id)
        
        if age is None:
            return True  # Not cached
        
        return age > threshold_seconds
