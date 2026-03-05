import logging
from typing import cast
from collections.abc import Awaitable
from redis.asyncio import Redis, ConnectionPool
from redis.exceptions import RedisError, ConnectionError as RedisConnectionError

from infra.config import config

logger = logging.getLogger(__name__)

redis_pool: ConnectionPool | None = None
redis_client: Redis | None = None


async def get_redis_client() -> Redis | None:
    """Get or create Redis client"""
    global redis_client, redis_pool
    
    if redis_client is None:
        try:
            redis_url = config.REDIS_URL
            if not redis_url:
                logger.debug("Redis URL not configured")
                return None
            
            redis_pool = ConnectionPool.from_url(  # pyright: ignore[reportUnknownMemberType]
                redis_url,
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
            await redis_pool.disconnect()
            redis_pool = None
        except Exception as e:
            logger.warning(f"Error closing Redis pool: {e}")


async def test_redis_connection() -> bool:
    """Test Redis connection"""
    client = await get_redis_client()
    if not client:
        return False
    
    try:
        ping_result = client.ping()  # pyright: ignore[reportUnknownMemberType]
        _ = await cast(Awaitable[bool], ping_result)
        
        logger.debug("Redis connection test successful")
        return True
    except (RedisError, RedisConnectionError) as e:
        logger.warning(f"Redis connection test failed: {e}")
        return False


async def set_service_heartbeat(service_name: str, timestamp: str, ttl: int = 600) -> bool:
    """Infrastructure: Just writes a heartbeat timestamp to Redis."""
    client = await get_redis_client()
    if not client:
        return False
    try:
        key = f"service:{service_name}:heartbeat"
        await client.set(key, timestamp, ex=ttl)
        return True
    except Exception as e:
        logger.warning(f"Failed to set heartbeat for {service_name}: {e}")
        return False


async def get_service_heartbeat(service_name: str) -> str | None:
    """Infrastructure: Just reads a heartbeat timestamp from Redis."""
    client = await get_redis_client()
    if not client:
        return None
    try:
        key = f"service:{service_name}:heartbeat"
        val = await client.get(key)
        if val:
            return val.decode() if isinstance(val, bytes) else val
    except Exception as e:
        logger.warning(f"Failed to get heartbeat for {service_name}: {e}")
    return None
