"""
Bot authentication utilities for verifying requests from Telegram bot.

Uses HMAC-SHA256 signature verification to ensure requests are from the authorized bot.
"""

import hmac
import hashlib
from typing import Optional
from fastapi import HTTPException, status, Request, Header
from fastapi.security import HTTPBearer

from app.config.settings import config
from app.core.logging import logger
from app.core.error_codes import ErrorCode


async def verify_bot_signature(request: Request) -> None:
    """
    Verify HMAC signature from Telegram bot.
    
    This dependency verifies that requests to bot-only endpoints are actually
    coming from the authorized Telegram bot by checking an HMAC signature.
    
    Args:
        request: FastAPI request object
        
    Raises:
        HTTPException: 401 if signature is missing or invalid
    """
    if not config.BOT_SECRET_KEY:
        logger.error("BOT_SECRET_KEY not configured - bot authentication disabled")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Bot authentication not configured"
        )
    
    # Get signature from header
    x_bot_signature = request.headers.get("X-Bot-Signature")
    
    if not x_bot_signature:
        logger.warning("Missing X-Bot-Signature header in bot request")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": ErrorCode.INVALID_BOT_SIGNATURE.value,
                "message": "Missing bot signature"
            },
            headers={"WWW-Authenticate": "Bot-Signature"}
        )
    
    # Read request body and store it in request.state for later use
    try:
        body = await request.body()
        # Store body in request state so endpoint can read it again
        request.state.body = body
    except Exception as e:
        logger.error(f"Error reading request body for signature verification: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to read request body"
        )
    
    if not body:
        logger.warning("Empty request body in bot request")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request body is required for signature verification"
        )
    
    # Calculate expected signature
    expected_signature = hmac.new(
        config.BOT_SECRET_KEY.encode('utf-8'),
        body,
        hashlib.sha256
    ).hexdigest()
    
    # Use constant-time comparison to prevent timing attacks
    if not hmac.compare_digest(x_bot_signature, expected_signature):
        logger.warning(f"Invalid bot signature: {x_bot_signature[:16]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": ErrorCode.INVALID_BOT_SIGNATURE.value,
                "message": "Invalid bot signature"
            },
            headers={"WWW-Authenticate": "Bot-Signature"}
        )
    
    logger.debug("Bot signature verified successfully")


def generate_bot_signature(body: bytes, secret_key: str) -> str:
    """
    Generate HMAC signature for bot requests.
    
    Args:
        body: Request body bytes
        secret_key: Shared secret key
        
    Returns:
        Hex-encoded HMAC-SHA256 signature
    """
    return hmac.new(
        secret_key.encode('utf-8'),
        body,
        hashlib.sha256
    ).hexdigest()

