from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
import logging
from typing import cast

from sqlalchemy import AsyncAdaptedQueuePool, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine, AsyncSession
import sqlalchemy as sa

from infra.config import config

logger = logging.getLogger(__name__)

# Stub for Better Auth table
from shared.models.core.base import BaseOrm

_ = sa.Table(
    'user',
    BaseOrm.metadata,  # pyright: ignore[reportAny]
    sa.Column('id', sa.String(), primary_key=True),
    extend_existing=True,
)

async_url = config.get_async_database_url()
engine = create_async_engine(
    async_url,
    pool_pre_ping=True,
    poolclass=AsyncAdaptedQueuePool,
    pool_size=config.POSTGRES_POOL_SIZE,
    max_overflow=config.POSTGRES_MAX_OVERFLOW,
    pool_recycle=config.POSTGRES_POOL_RECYCLE,
    pool_timeout=config.POSTGRES_POOL_TIMEOUT,
    connect_args={
        "server_settings": {"application_name": config.PROJECT_NAME},
        "command_timeout": 60,
    },
    echo=False,
)
sessionmaker = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Context manager for database sessions"""
    session = sessionmaker()
    try:
        yield session
        await session.commit()
    except Exception as e:
        await session.rollback()
        if "TooManyConnections" in str(e) or "connection" in str(e).lower():
            pool = cast(AsyncAdaptedQueuePool, engine.pool)
            logger.error(f"Connection Pool Error | Pool size: {pool.size()}, Checked out: {pool.checkedout()}")
        raise
    finally:
        await session.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database sessions"""
    session = sessionmaker()
    try:
        yield session
        await session.commit()
    except Exception as e:
        await session.rollback()
        if "TooManyConnections" in str(e) or "connection" in str(e).lower():
            pool = cast(AsyncAdaptedQueuePool, engine.pool)
            logger.error(f"Connection Pool Error | Pool size: {pool.size()}, Checked out: {pool.checkedout()}")
        raise
    finally:
        await session.close()


async def get_pool_status() -> dict[str, int]:
    """Get current connection pool status"""
    pool = cast(AsyncAdaptedQueuePool, engine.pool)
    max_overflow = getattr(pool, '_max_overflow', 10)
    return {
        "pool_size": pool.size(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
        "max_overflow": max_overflow,
        "pool_max_size": pool.size() + max_overflow,
    }


async def shutdown() -> None:
    """Shutdown the database engine"""
    await engine.dispose()
    logger.info("Database engine shutdown complete")


async def check_database_connection() -> bool:
    """Check if database connection is available"""
    try:
        async with engine.begin() as conn:
            _ = await conn.execute(text("SELECT 1"))
        logger.info("Database connection check successful")
        return True
    except Exception as e:
        logger.error(f"Database connection check failed: {e}")
        return False
