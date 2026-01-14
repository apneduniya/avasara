"""
Base cache service for centralized cache operations.

Provides generic cache operations with error handling and Upstash compatibility.
"""

import json
import typing as t
from abc import ABC, abstractmethod
from typing import Optional, TypeVar, Any, Dict

from redis import Redis  # pyright: ignore[reportAttributeAccessIssue]
from redis.exceptions import RedisError, ConnectionError as RedisConnectionError, TimeoutError as RedisTimeoutError

from infra.redis_client.client import get_redis_client
from infra.config import config
from app.core.logging import logger

T = TypeVar('T')


class BaseCacheService(ABC):
    """
    Abstract base class for all cache services.
    
    Provides common cache operations with error handling and Upstash compatibility.
    All cache services should extend this class.
    """
    
    def __init__(
        self,
        cache_type: str,
        default_ttl: Optional[int] = None,
        version: t.Optional[str] = None
    ):
        """
        Initialize base cache service.
        
        Args:
            cache_type: Cache type identifier (e.g., "for_you", "stats")
            default_ttl: Default TTL in seconds (uses config default if None)
            version: Cache version (uses config default if None)
        """
        self.cache_type = cache_type
        self.default_ttl = default_ttl or config.REDIS_DEFAULT_TTL
        self.version = version or config.REDIS_DEFAULT_VERSION
    
    @abstractmethod
    def get_cache_key(self, *args, **kwargs) -> str:
        """
        Build cache key for this service.
        
        Must be implemented by subclasses.
        
        Args:
            *args: Positional arguments for key construction
            **kwargs: Keyword arguments for key construction
            
        Returns:
            Cache key string
        """
        pass
    
    async def get_cached(self, key: str) -> Optional[Any]:
        """
        Get cached value by key.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value (deserialized) or None if not found/error
        """
        client = await get_redis_client()
        if not client:
            logger.debug(f"Redis client not available, skipping cache get for key: {key}")
            return None
        
        try:
            cached_data = await client.get(key)
            
            if cached_data is None:
                logger.debug(f"Cache miss for key: {key}")
                return None
            
            # Deserialize JSON
            if isinstance(cached_data, bytes):
                cached_data = cached_data.decode('utf-8')
            
            data = json.loads(cached_data)
            logger.debug(f"Cache hit for key: {key}")
            return data
            
        except (RedisError, RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(
                f"Redis error getting cache for key {key}: {e}",
                exc_info=False
            )
            return None
        except json.JSONDecodeError as e:
            logger.warning(
                f"JSON decode error for cache key {key}: {e}",
                exc_info=False
            )
            return None
        except Exception as e:
            logger.error(
                f"Unexpected error getting cache for key {key}: {e}",
                exc_info=True
            )
            return None
    
    async def set_cached(self, key: str, data: Any, ttl: Optional[int] = None) -> None:
        """
        Set cached value with TTL.
        
        Args:
            key: Cache key
            data: Data to cache (will be JSON serialized)
            ttl: Time to live in seconds (uses default if None)
        """
        client = await get_redis_client()
        if not client:
            logger.debug(f"Redis client not available, skipping cache set for key: {key}")
            return
        
        try:
            # Serialize to JSON
            serialized_data = json.dumps(data, default=str)  # default=str handles datetime
            
            # Use provided TTL or default
            cache_ttl = ttl if ttl is not None else self.default_ttl
            
            await client.setex(key, cache_ttl, serialized_data)
            logger.debug(f"Cached data for key: {key} with TTL: {cache_ttl}s")
            
        except (RedisError, RedisConnectionError, RedisTimeoutError) as e:
            # Log warning but don't crash - graceful degradation
            logger.warning(
                f"Redis error setting cache for key {key}: {e}",
                exc_info=False
            )
        except (TypeError, ValueError) as e:
            logger.warning(
                f"JSON serialization error for cache key {key}: {e}",
                exc_info=False
            )
        except Exception as e:
            logger.error(
                f"Unexpected error setting cache for key {key}: {e}",
                exc_info=True
            )
    
    async def invalidate_cache(self, key: str) -> None:
        """
        Invalidate (delete) a specific cache key.
        
        Args:
            key: Cache key to invalidate
        """
        client = await get_redis_client()
        if not client:
            logger.debug(f"Redis client not available, skipping cache invalidation for key: {key}")
            return
        
        try:
            await client.delete(key)
            logger.debug(f"Invalidated cache key: {key}")
        except (RedisError, RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(
                f"Redis error invalidating cache for key {key}: {e}",
                exc_info=False
            )
        except Exception as e:
            logger.error(
                f"Unexpected error invalidating cache for key {key}: {e}",
                exc_info=True
            )
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all cache keys matching a pattern.
        
        Args:
            pattern: Key pattern (e.g., "for_you:*:v1")
            
        Returns:
            Number of keys deleted
        """
        client = await get_redis_client()
        if not client:
            logger.debug(f"Redis client not available, skipping pattern invalidation: {pattern}")
            return 0
        
        try:
            deleted_count = 0
            async for key in client.scan_iter(match=pattern):
                await client.delete(key)
                deleted_count += 1
            
            logger.info(f"Invalidated {deleted_count} cache keys matching pattern: {pattern}")
            return deleted_count
            
        except (RedisError, RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(
                f"Redis error invalidating cache pattern {pattern}: {e}",
                exc_info=False
            )
            return 0
        except Exception as e:
            logger.error(
                f"Unexpected error invalidating cache pattern {pattern}: {e}",
                exc_info=True
            )
            return 0
    
    async def exists(self, key: str) -> bool:
        """
        Check if a cache key exists.
        
        Args:
            key: Cache key to check
            
        Returns:
            True if key exists, False otherwise
        """
        client = await get_redis_client()
        if not client:
            return False
        
        try:
            exists = await client.exists(key)
            return bool(exists)
        except (RedisError, RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(
                f"Redis error checking cache existence for key {key}: {e}",
                exc_info=False
            )
            return False
        except Exception as e:
            logger.error(
                f"Unexpected error checking cache existence for key {key}: {e}",
                exc_info=True
            )
            return False
    
    async def get_ttl(self, key: str) -> Optional[int]:
        """
        Get remaining TTL (time to live) for a cache key in seconds.
        
        Args:
            key: Cache key to check
            
        Returns:
            Remaining TTL in seconds, None if key doesn't exist, or -1 if key exists but has no expiration
        """
        client = await get_redis_client()
        if not client:
            return None
        
        try:
            ttl = await client.ttl(key)
            if ttl == -2:  # Key doesn't exist
                return None
            return ttl  # -1 means no expiration, positive number is seconds remaining
        except (RedisError, RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(
                f"Redis error getting TTL for key {key}: {e}",
                exc_info=False
            )
            return None
        except Exception as e:
            logger.error(
                f"Unexpected error getting TTL for key {key}: {e}",
                exc_info=True
            )
            return None

