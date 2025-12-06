"""
Authentication service for verifying user sessions via better-auth.

This service handles verification of user sessions by querying the database
directly, since better-auth stores sessions in the same database.
"""

from datetime import datetime
from sqlalchemy import text
from fastapi import HTTPException, status

from app.repository.core.session import get_db_session
from app.core.logging import logger


class SessionVerificationError(Exception):
    """Raised when session verification fails"""
    pass


class AuthService:
    """Service for verifying user authentication via better-auth"""
    
    async def verify_session_token(self, session_token: str) -> dict:
        """
        Verify a session token by querying the better-auth database directly.
        
        Better-auth stores sessions in the "session" table and users in the "user" table.
        We query these tables directly since we have access to the same database.
        
        Args:
            session_token: The session token from better-auth
            
        Returns:
            dict: User data from the session containing 'user' key with user info
            
        Raises:
            HTTPException: If the session is invalid or expired
        """
        try:
            async with get_db_session() as db_session:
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
                # Convert datetime objects to ISO format strings for JSON serialization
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
                
        except HTTPException:
            # Re-raise HTTP exceptions
            raise
        except Exception as e:
            logger.error(f"Unexpected error verifying session: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal error during session verification"
            )
    
    async def get_user_id_from_token(self, session_token: str) -> str:
        """
        Get user ID from a session token.
        
        Args:
            session_token: The session token from better-auth
            
        Returns:
            str: User ID
            
        Raises:
            HTTPException: If the session is invalid
        """
        session_data = await self.verify_session_token(session_token)
        return session_data["user"]["id"]


# Singleton instance
auth_service = AuthService()

