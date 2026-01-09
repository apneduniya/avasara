import os
import logging
from typing import Optional
from redis import Redis, ConnectionPool
from redis.exceptions import RedisError, ConnectionError as RedisConnectionError

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "")

redis_pool: Optional[ConnectionPool] = None
redis_client: Optional[Redis] = None


async def get_redis_client() -> Optional[Redis]:
    """Get or create Redis client"""
    global redis_client, redis_pool
    
    if not REDIS_URL:
        logger.debug("Redis URL not configured")
        return None
    
    if redis_client is None:
        try:
            redis_pool = ConnectionPool.from_url(
                REDIS_URL,
                max_connections=10,
                decode_responses=False,
                retry_on_timeout=True,
                socket_connect_timeout=5,
                socket_timeout=5,
            )
            redis_client = Redis(connection_pool=redis_pool)
            logger.info("Redis client initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Redis: {e}")
            return None
    
    return redis_client


async def close_redis() -> None:
    """Close Redis client"""
    global redis_client, redis_pool
    
    if redis_client:
        try:
            await redis_client.aclose()
            redis_client = None
            logger.info("Redis client closed")
        except Exception as e:
            logger.warning(f"Error closing Redis: {e}")
    
    if redis_pool:
        try:
            await redis_pool.aclose()
            redis_pool = None
        except Exception as e:
            logger.warning(f"Error closing Redis pool: {e}")


async def test_redis_connection() -> bool:
    """Test Redis connection"""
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
