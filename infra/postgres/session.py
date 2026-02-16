from contextlib import asynccontextmanager, contextmanager
from collections.abc import AsyncGenerator, Generator
import asyncio
import logging
import weakref
from typing import cast, Optional

from sqlalchemy import AsyncAdaptedQueuePool, text, create_engine, Engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine, AsyncSession, AsyncEngine
from sqlalchemy.orm import sessionmaker as sync_sessionmaker, Session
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

# Store engines per event loop to avoid cross-loop connection issues
# WeakValueDictionary auto-cleans when loops are garbage collected
_loop_engines: weakref.WeakValueDictionary[int, AsyncEngine] = weakref.WeakValueDictionary()
_loop_sessionmakers: dict[int, async_sessionmaker[AsyncSession]] = {}

# Legacy global engine for backwards compatibility (created lazily)
_global_engine: Optional[AsyncEngine] = None
_global_sessionmaker: Optional[async_sessionmaker[AsyncSession]] = None

# Synchronous engine and sessionmaker (created lazily)
_sync_engine: Optional[Engine] = None
_sync_sessionmaker: Optional[sync_sessionmaker[Session]] = None


def _create_engine() -> AsyncEngine:
    """Create a new async engine instance."""
    async_url = config.get_async_database_url()
    return create_async_engine(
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


def _create_sync_engine() -> Engine:
    """Create a new synchronous engine instance."""
    url = config.get_database_url()
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=config.POSTGRES_POOL_SIZE,
        max_overflow=config.POSTGRES_MAX_OVERFLOW,
        pool_recycle=config.POSTGRES_POOL_RECYCLE,
        pool_timeout=config.POSTGRES_POOL_TIMEOUT,
        connect_args={
            "application_name": config.PROJECT_NAME,
        },
        echo=False,
    )


def _get_engine_for_loop() -> tuple[AsyncEngine, async_sessionmaker[AsyncSession]]:
    """Get or create an engine for the current event loop.
    
    This ensures that each event loop has its own engine and connection pool,
    preventing cross-loop connection issues when running async code in threads.
    """
    try:
        loop = asyncio.get_running_loop()
        loop_id = id(loop)
    except RuntimeError:
        # No running loop - use global engine (will be created on first use)
        global _global_engine, _global_sessionmaker
        if _global_engine is None:
            _global_engine = _create_engine()
            _global_sessionmaker = async_sessionmaker(
                bind=_global_engine,
                expire_on_commit=False,
                autocommit=False,
                autoflush=False
            )
        return _global_engine, _global_sessionmaker  # type: ignore[return-value]
    
    # Check if we have an engine for this loop
    if loop_id not in _loop_sessionmakers:
        logger.debug(f"Creating new database engine for event loop {loop_id}")
        new_engine = _create_engine()
        _loop_engines[loop_id] = new_engine
        _loop_sessionmakers[loop_id] = async_sessionmaker(
            bind=new_engine,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False
        )
    
    return _loop_engines[loop_id], _loop_sessionmakers[loop_id]


# Create legacy globals lazily via property-like access
@property
def engine() -> AsyncEngine:
    """Get the global engine (for backwards compatibility)."""
    eng, _ = _get_engine_for_loop()
    return eng



@property
def sessionmaker() -> async_sessionmaker[AsyncSession]:
    """Get the sessionmaker for the current loop."""
    _, sm = _get_engine_for_loop()
    return sm


# For module-level access, create proxy objects
class _EngineProxy:
    """Proxy that returns the appropriate engine for the current loop."""
    def __getattr__(self, name: str):
        eng, _ = _get_engine_for_loop()
        return getattr(eng, name)
    
    @property
    def pool(self):
        eng, _ = _get_engine_for_loop()
        return eng.pool


class _SessionmakerProxy:
    """Proxy that returns the appropriate sessionmaker for the current loop."""
    def __call__(self):
        _, sm = _get_engine_for_loop()
        return sm()


engine = _EngineProxy()  # type: ignore[assignment]
sessionmaker = _SessionmakerProxy()  # type: ignore[assignment]


def get_sync_engine() -> Engine:
    """Get or create the global synchronous engine."""
    global _sync_engine
    if _sync_engine is None:
        _sync_engine = _create_sync_engine()
    return _sync_engine


def get_sync_sessionmaker() -> sync_sessionmaker[Session]:
    """Get or create the global synchronous sessionmaker."""
    global _sync_sessionmaker
    if _sync_sessionmaker is None:
        eng = get_sync_engine()
        _sync_sessionmaker = sync_sessionmaker(
            bind=eng,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False
        )
    return _sync_sessionmaker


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


@contextmanager
def get_sync_db_session() -> Generator[Session, None, None]:
    """Context manager for synchronous database sessions"""
    session_factory = get_sync_sessionmaker()
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        if "TooManyConnections" in str(e) or "connection" in str(e).lower():
            eng = get_sync_engine()
            logger.error(f"Sync Connection Pool Error | Pool size: {eng.pool.size()}, Checked out: {eng.pool.checkedout()}")
        raise
    finally:
        session.close()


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
    """Shutdown all database engines"""
    # Dispose engines for all loops
    for loop_id, eng in list(_loop_engines.items()):
        try:
            await eng.dispose()
        except Exception as e:
            logger.warning(f"Error disposing engine for loop {loop_id}: {e}")
    _loop_engines.clear()
    _loop_sessionmakers.clear()
    
    # Also dispose global engine if it exists
    global _global_engine, _global_sessionmaker
    if _global_engine is not None:
        try:
            await _global_engine.dispose()
        except Exception as e:
            logger.warning(f"Error disposing global engine: {e}")
        _global_engine = None
        _global_sessionmaker = None

    # Dispose synchronous engine if it exists
    global _sync_engine, _sync_sessionmaker
    if _sync_engine is not None:
        try:
            _sync_engine.dispose()
        except Exception as e:
            logger.warning(f"Error disposing sync engine: {e}")
        _sync_engine = None
        _sync_sessionmaker = None
    
    logger.info("Database engine shutdown complete")


async def check_database_connection() -> bool:
    """Check if database connection is available"""
    try:
        eng, _ = _get_engine_for_loop()
        async with eng.begin() as conn:
            _ = await conn.execute(text("SELECT 1"))
        logger.info("Database connection check successful")
        return True
    except Exception as e:
        logger.error(f"Database connection check failed: {e}")
        return False
