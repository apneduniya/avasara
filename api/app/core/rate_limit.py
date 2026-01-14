"""
Rate limiting configuration and utilities.
"""

from typing import Optional
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from starlette.requests import Request

from infra.config import config
from app.core.logging import logger
from infra.redis_client.client import get_redis_client


# Initialize rate limiter
# Use Redis for distributed rate limiting if available, otherwise use in-memory storage
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=config.RATE_LIMIT_STORAGE_URL if hasattr(config, 'RATE_LIMIT_STORAGE_URL') and config.RATE_LIMIT_STORAGE_URL else "memory://",
    default_limits=["1000/hour"] if config.ENVIRONMENT == "production" else [],
    headers_enabled=True,
)


def get_rate_limit_key(request: Request) -> str:
    """
    Get rate limit key for the request.
    
    For authenticated requests, use user ID.
    For unauthenticated requests, use IP address.
    """
    # Try to get user ID from request state (set by auth dependency)
    user_id = getattr(request.state, 'user_id', None)
    if user_id:
        return f"user:{user_id}"
    
    # Fall back to IP address
    return get_remote_address(request)


# Rate limit decorators for different endpoint types
def public_rate_limit(requests: int = 10, period: int = 60):
    """
    Rate limit for public endpoints (10 requests per minute by default).
    
    Usage:
        @router.get("/public-endpoint")
        @public_rate_limit(requests=10, period=60)
        async def public_endpoint():
            ...
    """
    return limiter.limit(f"{requests}/{period}second", key_func=get_remote_address)


def authenticated_rate_limit(requests: int = 60, period: int = 60):
    """
    Rate limit for authenticated endpoints (60 requests per minute by default).
    
    Usage:
        @router.get("/protected-endpoint")
        @authenticated_rate_limit(requests=60, period=60)
        async def protected_endpoint(user_id: str = Depends(get_current_user_id)):
            ...
    """
    return limiter.limit(f"{requests}/{period}second", key_func=get_rate_limit_key)


def critical_rate_limit(requests: int = 5, period: int = 60):
    """
    Rate limit for critical endpoints like authentication or sensitive operations.
    
    Usage:
        @router.put("/critical-endpoint")
        @critical_rate_limit(requests=5, period=60)
        async def critical_endpoint():
            ...
    """
    return limiter.limit(f"{requests}/{period}second", key_func=get_remote_address)


def setup_rate_limiting(app):
    """
    Setup rate limiting for the FastAPI app.
    
    Args:
        app: FastAPI application instance
    """
    if not getattr(config, 'RATE_LIMIT_ENABLED', True):
        logger.info("Rate limiting is disabled")
        return
    
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    logger.info("Rate limiting enabled")

