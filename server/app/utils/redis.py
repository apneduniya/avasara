"""
Redis client utility for Upstash Redis connection management.

Provides async Redis client with connection pooling and graceful error handling.
Compatible with Upstash Redis service.
"""

from typing import Optional
from redis.asyncio import Redis, ConnectionPool
from redis.exceptions import RedisError, ConnectionError as RedisConnectionError

from app.config.settings import config
from app.core.logging import logger

# Global Redis client and pool
redis_pool: Optional[ConnectionPool] = None
redis_client: Optional[Redis] = None


async def get_redis_client() -> Optional[Redis]:
    """
    Get or create Redis client with connection pooling.
    
    Returns:
        Redis client instance or None if Redis URL is not configured
        
    Note:
        - Uses connection pooling for efficient resource management
        - decode_responses=False for Upstash compatibility (works with bytes)
        - Gracefully returns None if Redis is not configured
    """
    global redis_client, redis_pool
    
    if not config.REDIS_URL:
        logger.debug("Redis URL not configured, skipping Redis client initialization")
        return None
    
    if redis_client is None:
        try:
            redis_pool = ConnectionPool.from_url(
                config.REDIS_URL,
                max_connections=10,
                decode_responses=False,  # Upstash works with bytes
                retry_on_timeout=True,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
            redis_client = Redis(connection_pool=redis_pool)
            logger.info("Redis client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Redis client: {e}", exc_info=True)
            return None
    
    return redis_client


async def close_redis() -> None:
    """
    Close Redis client and connection pool.
    
    Should be called during application shutdown.
    """
    global redis_client, redis_pool
    
    if redis_client:
        try:
            await redis_client.aclose()
            redis_client = None
            logger.info("Redis client closed")
        except Exception as e:
            logger.warning(f"Error closing Redis client: {e}", exc_info=True)
    
    if redis_pool:
        try:
            await redis_pool.aclose()
            redis_pool = None
            logger.info("Redis connection pool closed")
        except Exception as e:
            logger.warning(f"Error closing Redis pool: {e}", exc_info=True)


async def test_redis_connection() -> bool:
    """
    Test Redis connection by performing a simple PING operation.
    
    Returns:
        True if connection is successful, False otherwise
    """
    client = await get_redis_client()
    if not client:
        return False
    
    try:
        await client.ping()
        logger.debug("Redis connection test successful")
        return True
    except (RedisError, RedisConnectionError) as e:
        logger.warning(f"Redis connection test failed: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error testing Redis connection: {e}", exc_info=True)
        return False

