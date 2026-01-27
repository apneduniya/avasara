import asyncio
import logging
import sys
import os

# Add the root directory to sys.path to allow imports from app and infra
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from infra.redis_client.client import get_redis_client, close_redis

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def invalidate_all_cache():
    """
    Invalidates all keys in the Redis database.
    This script uses FLUSHDB to clear all keys from the currently selected database.
    """
    redis = await get_redis_client()
    if not redis:
        logger.error("Could not connect to Redis. Check your REDIS_URL in .env or config.")
        return

    try:
        logger.info("Invalidating all Redis cache...")
        # flushdb() clears the current database
        await redis.flushdb()
        logger.info("Successfully invalidated all Redis cache.")
    except Exception as e:
        logger.error(f"Failed to invalidate Redis cache: {e}")
    finally:
        await close_redis()

if __name__ == "__main__":
    try:
        asyncio.run(invalidate_all_cache())
    except KeyboardInterrupt:
        logger.info("Script interrupted by user.")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
