import functools
import hashlib
import json
from typing import Any, Callable, Optional, TypeVar

from fastapi import Request

from app.core.logging import logger
from infra.config import config
from infra.redis_client.client import get_redis_client

T = TypeVar("T")

def cached(ttl: int = 1800, key_prefix: str = "cache", skip_if_empty: bool = False):
    """
    Decorator to cache endpoint responses in Redis.
    
    Args:
        ttl: Time to live in seconds (default: 30 minutes)
        key_prefix: Prefix for the cache key
        skip_if_empty: If True, don't cache responses that have empty data (total_count == 0)
    """
    def decorator(func: Callable[..., Any]):
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            # Try to get request from kwargs or args
            request: Optional[Request] = kwargs.get("request")
            if not request:
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break
            
            # If no request, we can't easily build a cache key from params
            # fallback to simple function call
            if not request:
                return await func(*args, **kwargs)

            # Build cache key from query params and user ID if available
            # We include the path to prevent key collisions across different endpoints
            # We also include the Redis version from config
            
            # Dynamic bypass check (public search can spam cache)
            if request and hasattr(request.state, "skip_cache") and request.state.skip_cache:
                logger.debug(f"⏩ Cache BYPASS | {request.url.path}")
                return await func(*args, **kwargs)

            cache_params = {
                k: v for k, v in request.query_params.items()
            }
            
            # Add authenticated user ID to cache key if available
            user_id = kwargs.get("authenticated_user_id") or "anonymous"
            
            # Create unique hash including path and params
            key_data = {
                "path": request.url.path,
                "params": cache_params,
                "version": config.REDIS_DEFAULT_VERSION
            }
            
            param_hash = hashlib.md5(
                json.dumps(key_data, sort_keys=True).encode()
            ).hexdigest()
            # Build cache key - ensure version prefix is only added once
            if key_prefix.startswith(f"{config.REDIS_DEFAULT_VERSION}:"):
                cache_key = f"{key_prefix}:{user_id}:{param_hash}"
            else:
                cache_key = f"{config.REDIS_DEFAULT_VERSION}:{key_prefix}:{user_id}:{param_hash}"
            
            redis = await get_redis_client()
            if redis:
                try:
                    cached_data = await redis.get(cache_key)
                    if cached_data:
                        logger.info(f"🚀 Cache HIT | {request.url.path} | Key: {cache_key}")
                        data = json.loads(cached_data.decode('utf-8'))
                        return data
                    else:
                        logger.debug(f"Cache MISS | {request.url.path} | Key: {cache_key}")
                except Exception as e:
                    logger.debug(f"Cache read error: {e}")

            # Call the actual function
            result = await func(*args, **kwargs)
            
            # Cache the result if successful
            if redis and result:
                try:
                    # Handle both Pydantic models and dicts
                    if hasattr(result, "model_dump"):
                        serializable_result = result.model_dump(mode='json')
                    else:
                        serializable_result = result
                    
                    # Check if we should skip caching empty results
                    should_cache = True
                    if skip_if_empty:
                        # We look for BackendAPIResponse structure
                        # result.data should be PageResponseSchema-like
                        data_obj = serializable_result.get("data") if isinstance(serializable_result, dict) else getattr(result, "data", None)
                        if data_obj:
                            total_count = data_obj.get("total_count") if isinstance(data_obj, dict) else getattr(data_obj, "total_count", None)
                            if total_count == 0:
                                should_cache = False
                                logger.info(f"⏭️ Cache SKIP (empty result) | {request.url.path}")

                    if should_cache:
                        await redis.setex(
                            cache_key,
                            ttl,
                            json.dumps(serializable_result, default=str)
                        )
                        logger.info(f"💾 Cache SET | {request.url.path} | TTL: {ttl}s")
                except Exception as e:
                    logger.debug(f"Cache write error: {e}")
            
            return result
        return wrapper
    return decorator


async def invalidate_cache(key_pattern: str):
    """
    Invalidate cache keys matching a pattern.
    Automatically handles version prefix.
    Example: invalidate_cache("opportunities:for-you:*")
    """
    # Ensure pattern starts with the version prefix
    if not key_pattern.startswith(f"{config.REDIS_DEFAULT_VERSION}:"):
        full_pattern = f"{config.REDIS_DEFAULT_VERSION}:{key_pattern}"
    else:
        full_pattern = key_pattern

    redis = await get_redis_client()
    if redis:
        try:
            keys = await redis.keys(full_pattern)
            if keys:
                await redis.delete(*keys)
                logger.info(f"🧹 Cache invalidated for pattern: {full_pattern} ({len(keys)} keys)")
        except Exception as e:
            logger.error(f"Failed to invalidate cache: {e}")
