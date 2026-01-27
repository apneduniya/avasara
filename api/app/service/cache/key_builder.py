"""
Cache key builder utility for consistent key patterns.

Provides centralized key construction with versioning support.
"""

from typing import List
from app.service.cache.types import CacheType


from infra.config import config


class CacheKeyBuilder:
    """
    Utility class for building consistent cache keys.
    
    Pattern: {cache_type}:{part1}:{part2}:...:{version}
    
    Examples:
        - build_key(CacheType.FOR_YOU, "user123", version="v1") 
          → "for_you:user123:v1"
        - build_key(CacheType.STATS, "usd", version="v1") 
          → "stats:usd:v1"
    """
    
    @staticmethod
    def build_key(
        cache_type: CacheType | str,
        *parts: str,
        version: str | None = None
    ) -> str:
        """
        Build a cache key from cache type and parts.
        
        Args:
            cache_type: Cache type enum or string
            *parts: Variable number of string parts to include in key
            version: Version suffix (uses config.REDIS_DEFAULT_VERSION if None)
            
        Returns:
            Formatted cache key string
            
        Example:
            >>> CacheKeyBuilder.build_key(CacheType.FOR_YOU, "user123")
            'for_you:user123:v1'
            >>> CacheKeyBuilder.build_key(CacheType.STATS, "usd", "public")
            'stats:usd:public:v1'
        """
        # Convert enum to string if needed
        cache_type_str = cache_type.value if isinstance(cache_type, CacheType) else str(cache_type)
        
        # Filter out empty parts
        valid_parts = [str(part) for part in parts if part]
        
        # Use provided version or default from config
        version_str = version or config.REDIS_DEFAULT_VERSION
        
        # Build key: type:part1:part2:...:version
        key_parts: List[str] = [cache_type_str] + valid_parts + [version_str]
        
        return ":".join(key_parts)
    
    @staticmethod
    def build_pattern(
        cache_type: CacheType | str,
        *parts: str,
        version: str | None = None
    ) -> str:
        """
        Build a cache key pattern for bulk operations (e.g., SCAN, invalidate).
        
        Uses wildcard (*) for pattern matching.
        
        Args:
            cache_type: Cache type enum or string
            *parts: Variable number of string parts (can include wildcards)
            version: Version suffix (uses config.REDIS_DEFAULT_VERSION if None)
            
        Returns:
            Formatted cache key pattern string
            
        Example:
            >>> CacheKeyBuilder.build_pattern(CacheType.FOR_YOU, "*")
            'for_you:*:v1'
        """
        cache_type_str = cache_type.value if isinstance(cache_type, CacheType) else str(cache_type)
        
        valid_parts = [str(part) for part in parts if part]
        
        # Use provided version or default from config
        version_str = version or config.REDIS_DEFAULT_VERSION
        
        key_parts: List[str] = [cache_type_str] + valid_parts + [version_str]
        
        return ":".join(key_parts)

