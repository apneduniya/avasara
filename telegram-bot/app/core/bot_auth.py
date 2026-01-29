"""
Bot authentication utilities for signing requests to the server.

Uses HMAC-SHA256 signature to authenticate bot requests.
"""

import hmac
import hashlib
import json

from app.core.config import config
from app.core.logging import logger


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


def sign_request_data(data: dict) -> tuple[dict, str]:
    """
    Sign request data and return signature header.
    
    Args:
        data: Request data dictionary
        
    Returns:
        Tuple of (data dict, signature string)
    """
    if not config.BOT_SECRET_KEY:
        logger.warning("BOT_SECRET_KEY not configured - requests will not be signed")
        return data, ""
    
    # Convert data to compact, sorted JSON bytes for signing (must match server-side serialization)
    body_bytes = json.dumps(data, sort_keys=True, separators=(',', ':')).encode('utf-8')
    signature = generate_bot_signature(body_bytes, config.BOT_SECRET_KEY)
    
    return data, signature

