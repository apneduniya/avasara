import functools
import hashlib
import json
from typing import Any, Callable, Optional, TypeVar

from fastapi import Request

from app.core.logging import logger
from infra.redis_client.client import get_redis_client

T = TypeVar("T")

def cached(ttl: int = 1800, key_prefix: str = "cache"):
    """
    Decorator to cache endpoint responses in Redis.
    
    Args:
        ttl: Time to live in seconds (default: 30 minutes)
        key_prefix: Prefix for the cache key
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
            # We exclude some internal params like 'request', 'response', 'self'
            cache_params = {
                k: v for k, v in request.query_params.items()
            }
            
            # Add authenticated user ID to cache key if available
            user_id = kwargs.get("authenticated_user_id") or "anonymous"
            cache_params["user_id"] = str(user_id)
            
            # Create unique hash for parameters
            param_hash = hashlib.md5(
                json.dumps(cache_params, sort_keys=True).encode()
            ).hexdigest()
            cache_key = f"{key_prefix}:{param_hash}"
            
            redis = await get_redis_client()
            if redis:
                try:
                    cached_data = await redis.get(cache_key)
                    if cached_data:
                        logger.debug(f"Cache HIT for {request.url.path} | Key: {cache_key}")
                        data = json.loads(cached_data.decode('utf-8'))
                        return data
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
                        
                    await redis.setex(
                        cache_key,
                        ttl,
                        json.dumps(serializable_result, default=str)
                    )
                    logger.debug(f"Cached result for {request.url.path} | TTL: {ttl}s")
                except Exception as e:
                    logger.debug(f"Cache write error: {e}")
            
            return result
        return wrapper
    return decorator
