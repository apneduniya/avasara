"""
FastAPI dependencies for authentication.

Provides dependencies that can be used in route handlers to verify
user authentication and extract user information.
"""

from typing import Optional
from fastapi import Depends, HTTPException, status, Header, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.service.auth.session import auth_service
from app.core.logging import logger


# HTTP Bearer token security scheme
security = HTTPBearer(auto_error=False)


async def get_current_user_id(
    request: Request,
    authorization: Optional[HTTPAuthorizationCredentials] = Depends(security),
    x_user_id: Optional[str] = Header(None, alias="X-User-ID")
) -> str:
    """
    FastAPI dependency to get the current authenticated user ID.
    
    This dependency:
    1. Extracts the session token from the Authorization header
    2. Verifies the token with better-auth
    3. Returns the user ID
    
    Usage:
        @router.get("/protected-route")
        async def protected_route(user_id: str = Depends(get_current_user_id)):
            # user_id is guaranteed to be valid
            return {"user_id": user_id}
    
    Args:
        request: FastAPI request object (used to check for OPTIONS requests)
        authorization: HTTP Bearer token from Authorization header
        x_user_id: Optional user ID from X-User-ID header (for quick access, but still verified)
        
    Returns:
        str: The authenticated user's ID
        
    Raises:
        HTTPException: 401 if authentication fails
    """
    # Allow OPTIONS requests (CORS preflight) without authentication
    if request.method == "OPTIONS":
        # Return a dummy user ID for OPTIONS - this won't be used
        # The actual request will be authenticated
        return "OPTIONS_REQUEST"
    
    # Check if Authorization header is present
    if not authorization or not authorization.credentials:
        logger.warning("Missing Authorization header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    session_token = authorization.credentials
    
    try:
        # Verify the session token and get user ID
        user_id = await auth_service.get_user_id_from_token(session_token)
        
        # Optional: Verify that X-User-ID header matches (if provided)
        # This provides an extra layer of validation
        if x_user_id and x_user_id != user_id:
            logger.warning(
                f"User ID mismatch: header={x_user_id}, token={user_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User ID mismatch"
            )
        
        return user_id
        
    except HTTPException:
        # Re-raise HTTP exceptions (already properly formatted)
        raise
    except Exception as e:
        logger.error(f"Unexpected error in authentication: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication error"
        )


async def get_optional_user_id(
    authorization: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[str]:
    """
    FastAPI dependency to optionally get the current authenticated user ID.
    
    Unlike get_current_user_id, this dependency does not raise an exception
    if authentication fails. It returns None instead.
    
    Useful for routes that work for both authenticated and unauthenticated users.
    
    Usage:
        @router.get("/public-route")
        async def public_route(user_id: Optional[str] = Depends(get_optional_user_id)):
            if user_id:
                # User is authenticated
                return {"message": f"Hello, {user_id}"}
            else:
                # User is not authenticated
                return {"message": "Hello, guest"}
    
    Args:
        authorization: HTTP Bearer token from Authorization header
        
    Returns:
        Optional[str]: The authenticated user's ID, or None if not authenticated
    """
    if not authorization or not authorization.credentials:
        return None
    
    session_token = authorization.credentials
    
    try:
        user_id = await auth_service.get_user_id_from_token(session_token)
        return user_id
    except Exception:
        # Silently fail for optional authentication
        return None

