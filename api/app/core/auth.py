"""
FastAPI dependencies for authentication.

Provides dependencies that can be used in route handlers to verify
user authentication and extract user information.
"""

from datetime import datetime
from contextlib import AsyncExitStack
from fastapi import Depends, HTTPException, status, Header, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import text

from sqlalchemy.ext.asyncio import AsyncSession

from infra.postgres import get_db_session, get_db
from app.core.logging import logger


# =============================================================================
# AuthService - Session verification via better-auth
# =============================================================================

class SessionVerificationError(Exception):
    """Raised when session verification fails"""
    pass


class AuthService:
    """Service for verifying user authentication via better-auth"""
    
    async def verify_session_token(self, session_token: str, db_session_override: AsyncSession | None = None) -> dict:
        """Verify session token against database."""
        async with AsyncExitStack() as stack:
            db_session = db_session_override or await stack.enter_async_context(get_db_session())
            return await self._verify_session_token_internal(db_session, session_token)

    async def _verify_session_token_internal(self, db_session: AsyncSession, session_token: str) -> dict:
        # Query session and user tables to verify the token
        # Better-auth stores sessions with token, expiresAt, and userId
        query = text("""
            SELECT 
                s.id as session_id,
                s.token,
                s."expiresAt",
                s."userId",
                u.id as user_id,
                u.name,
                u.email,
                u."emailVerified",
                u.image,
                u."createdAt",
                u."updatedAt"
            FROM session s
            JOIN "user" u ON s."userId" = u.id
            WHERE s.token = :token AND s."expiresAt" > NOW()
            LIMIT 1
        """)
        
        result = await db_session.execute(query, {"token": session_token})
        row = result.fetchone()
        
        if not row:
            logger.warning(f"Session token not found or expired: {session_token[:20]}...")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session token"
            )
        
        # Build session data in the format expected by the rest of the application
        def format_datetime(dt):
            """Convert datetime to ISO format string or return None"""
            if dt is None:
                return None
            if isinstance(dt, datetime):
                return dt.isoformat()
            return dt
        
        session_data = {
            "user": {
                "id": row.user_id,
                "name": row.name,
                "email": row.email,
                "emailVerified": row.emailVerified,
                "image": row.image,
                "createdAt": format_datetime(row.createdAt),
                "updatedAt": format_datetime(row.updatedAt),
            },
            "session": {
                "id": row.session_id,
                "token": row.token,
                "userId": row.userId,
            },
        }
        
        logger.debug(f"Session verified for user: {row.user_id}")
        return session_data
    
    async def get_user_id_from_token(self, session_token: str, db_session: AsyncSession | None = None) -> str:
        """
        Get user ID from a session token.
        
        Args:
            session_token: The session token from better-auth
            db_session: Optional database session
            
        Returns:
            str: User ID
            
        Raises:
            HTTPException: If the session is invalid
        """
        session_data = await self.verify_session_token(session_token, db_session)
        return session_data["user"]["id"]


# Singleton instance
auth_service = AuthService()


# =============================================================================
# FastAPI Dependencies
# =============================================================================

# HTTP Bearer token security scheme
security = HTTPBearer(auto_error=False)


async def get_current_user_id(
    request: Request,
    authorization: HTTPAuthorizationCredentials | None = Depends(security),
    x_user_id: str | None = Header(None, alias="X-User-ID"),
    db: AsyncSession = Depends(get_db)
) -> str:
    """
    FastAPI dependency to get the current authenticated user ID.
    
    This dependency:
    1. Extracts the session token from the Authorization header
    2. Verifies the token with better-auth using the provided DB session
    3. Returns the user ID
    ...
    """
    # ... existing pre-auth checks ...
    if request.method == "OPTIONS":
        return "OPTIONS_REQUEST"
    
    if not authorization or not authorization.credentials:
        logger.warning("Missing Authorization header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    session_token = authorization.credentials
    
    try:
        # Verify the session token and get user ID using the shared DB session
        user_id = await auth_service.get_user_id_from_token(session_token, db)
        
        # Store user_id in request state for rate limiting
        request.state.user_id = user_id
        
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
    authorization: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> str | None:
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
        db: Optional database session
        
    Returns:
        Optional[str]: The authenticated user's ID, or None if not authenticated
    """
    if not authorization or not authorization.credentials:
        return None
    
    session_token = authorization.credentials
    
    try:
        user_id = await auth_service.get_user_id_from_token(session_token, db)
        return user_id
    except Exception:
        # Silently fail for optional authentication
        return None

