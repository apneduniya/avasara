from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy import AsyncAdaptedQueuePool, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine, AsyncSession

from app.config.settings import config
from app.models.core.base import BaseOrm
from app.core.logging import logger
import sqlalchemy as sa

# Add stub for external Better Auth table so SQLAlchemy can resolve FKs at runtime
sa.Table(
    'user',
    BaseOrm.metadata,
    sa.Column('id', sa.String(), primary_key=True),
    extend_existing=True,
)


async_url = config.get_async_database_url()
engine = create_async_engine(
    async_url,
    pool_pre_ping=True,
    poolclass=AsyncAdaptedQueuePool,
    pool_size=5,         # Base pool size - conservative to avoid exhausting PostgreSQL connections
    max_overflow=10,     # Additional connections for burst capacity (total max: 15)
    pool_recycle=3600,   # Recycle connections every hour to prevent stale connections
    pool_timeout=30,     # Wait up to 30 seconds for a connection from the pool
    connect_args={
        "server_settings": {
            "application_name": "avasara_server",
        },
        "command_timeout": 60,  # Connection timeout in seconds
    },
    echo=False,  # Set to True for SQL query logging (useful for debugging)
)
sessionmaker = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


@asynccontextmanager
async def get_db_session() -> AsyncSession:  # type: ignore
    """
    Context manager for database sessions.
    
    This is the low-level session manager. For FastAPI dependencies, use get_db() instead.
    """
    session = sessionmaker()
    try:
        yield session
        await session.commit()
    except Exception as e:
        await session.rollback()
        # Log connection pool errors specifically
        if "TooManyConnections" in str(e) or "connection" in str(e).lower():
            pool = engine.pool
            logger.error(
                f"❌ Connection Pool Error | "
                f"Pool size: {pool.size()}, Checked out: {pool.checkedout()}, "
                f"Overflow: {pool.overflow()}, Error: {str(e)[:200]}"
            )
        raise
    finally:
        await session.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database sessions.
    
    This dependency provides a database session that is automatically committed
    on success or rolled back on error. The session is automatically closed after
    the request completes.
    
    Usage:
        @router.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            # Use db session here
            result = await db.execute(select(User))
            return result.scalars().all()
    """
    session = sessionmaker()
    try:
        yield session
        await session.commit()
    except Exception as e:
        await session.rollback()
        # Log connection pool errors specifically
        if "TooManyConnections" in str(e) or "connection" in str(e).lower():
            pool = engine.pool
            logger.error(
                f"❌ Connection Pool Error | "
                f"Pool size: {pool.size()}, Checked out: {pool.checkedout()}, "
                f"Overflow: {pool.overflow()}, Error: {str(e)[:200]}"
            )
        raise
    finally:
        await session.close()


async def get_pool_status() -> dict:
    """
    Get current connection pool status for monitoring.
    
    Returns:
        dict: Pool status information including size, checked out, and overflow connections
    """
    pool = engine.pool
    max_overflow = getattr(pool, '_max_overflow', 10)  # Default to 10 if not accessible
    return {
        "pool_size": pool.size(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
        "max_overflow": max_overflow,
        "pool_max_size": pool.size() + max_overflow,
    }


async def shutdown() -> None:
    """Shutdown the database engine and close all connections."""
    if engine is not None:
        pool_status = await get_pool_status()
        logger.info(
            f"Shutting down database engine | "
            f"Pool status: {pool_status}"
        )
        await engine.dispose()
        logger.info("Database engine shutdown complete")


async def check_database_connection() -> bool:
    """
    Check if the database connection is available.
    
    Returns:
        bool: True if database is accessible, False otherwise
    """
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        
        # Log pool status for monitoring
        pool = engine.pool
        logger.debug(
            f"Database connection pool status | "
            f"Size: {pool.size()}, Checked out: {pool.checkedout()}, "
            f"Overflow: {pool.overflow()}"
        )
        logger.info("Database connection check successful")
        return True
    except Exception as e:
        pool = engine.pool
        logger.error(
            f"Database connection check failed | "
            f"Pool size: {pool.size()}, Checked out: {pool.checkedout()}, "
            f"Overflow: {pool.overflow()}, Error: {e}"
        )
        return False
