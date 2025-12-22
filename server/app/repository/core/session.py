from contextlib import asynccontextmanager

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
    pool_size=10,        # Increased from 5 for concurrent resource hubs (Karma, Superteam, Luma)
    max_overflow=20,     # Increased from 10 for peak load handling
    pool_recycle=3600,   # Recycle connections every hour to prevent stale connections
)
sessionmaker = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


@asynccontextmanager
async def get_db_session() -> AsyncSession:  # type: ignore
    session = sessionmaker()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def shutdown() -> None:
    if engine is not None:
        await engine.dispose()


async def check_database_connection() -> bool:
    """
    Check if the database connection is available.
    
    Returns:
        bool: True if database is accessible, False otherwise
    """
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Database connection check successful")
        return True
    except Exception as e:
        logger.error(f"Database connection check failed: {e}")
        return False
