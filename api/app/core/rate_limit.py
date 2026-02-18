"""
Rate limiting configuration and utilities.
"""

from typing import Optional
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from starlette.requests import Request
from starlette.responses import JSONResponse
from fastapi.encoders import jsonable_encoder

from infra.config import config
from app.core.logging import logger
import hashlib
from contextvars import ContextVar
from app.core.error_codes import ErrorCode, ErrorMessage

# Context variable to store the current request for rate limiting
current_request: ContextVar[Optional[Request]] = ContextVar("current_request", default=None)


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
    
    # Check for Authorization header (for cases where dependencies haven't run)
    auth = request.headers.get("Authorization")
    if auth and auth.startswith("Bearer "):
        token = auth[7:]
        # Use hash to keep key size manageable in Redis
        token_hash = hashlib.md5(token.encode()).hexdigest()
        return f"token:{token_hash}"
    
    # Fall back to IP address
    return get_remote_address(request)


def dynamic_rate_limit(anon_requests: int = 5, anon_period: str | int = "day", auth_requests: int = 10, auth_period: str | int = 60):
    """
    Flexible rate limit that applies different limits for guest vs authenticated users.
    
    Args:
        anon_requests: Max requests for guests
        anon_period: Period for guests (e.g. 60, "minute", "day")
        auth_requests: Max requests for authenticated users
        auth_period: Period for authenticated users (e.g. 60, "minute", "day")
    """
    def get_limit() -> str:
        # Get request from context variable
        request = current_request.get()
        if not request:
            # Fallback if context is not set
            return f"{anon_requests}/{anon_period}"
            
        # Check for auth - verify state (from dependency) or check header directly
        user_id = getattr(request.state, 'user_id', None)
        auth = request.headers.get("Authorization")
        is_auth = user_id is not None or (auth and auth.startswith("Bearer "))
        
        if is_auth:
            p = f"{auth_period}second" if isinstance(auth_period, int) else auth_period
            return f"{auth_requests}/{p}"
        else:
            p = f"{anon_period}second" if isinstance(anon_period, int) else anon_period
            return f"{anon_requests}/{p}"
            
    return limiter.limit(get_limit, key_func=get_rate_limit_key)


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


async def _custom_rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """
    Custom handler for rate limit exceeded errors.
    If the user is unauthenticated, provides a redirect hint to /auth.
    """
    user_id = getattr(request.state, "user_id", None)
    
    # Base error dictionary
    error_code = ErrorCode.RATE_LIMIT_EXCEEDED
    error_dict = {
        "success": False,
        "message": ErrorMessage.get_message(error_code),
        "error_code": error_code.value,
        "errors": [
            {
                "code": error_code.value,
                "message": str(exc.detail) if hasattr(exc, "detail") else ErrorMessage.get_message(error_code)
            }
        ]
    }
    
    # Add redirect hint if unauthenticated
    if not user_id:
        # Check if we're on the frontend URL or use a relative path
        auth_url = "/auth"
        error_dict["data"] = {"redirect_url": auth_url}
        error_dict["message"] = "Rate limit exceeded. Please sign in to increase your limits."

    response = JSONResponse(
        status_code=429,
        content=jsonable_encoder(error_dict)
    )
    
    # Inject rate limit headers (including Retry-After) using slowapi's built-in method
    view_rate_limit = getattr(request.state, "view_rate_limit", None)
    if view_rate_limit:
        limiter = request.app.state.limiter
        response = limiter._inject_headers(response, view_rate_limit)
        
    return response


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
    app.add_exception_handler(RateLimitExceeded, _custom_rate_limit_exceeded_handler)
    logger.info("Rate limiting enabled")


