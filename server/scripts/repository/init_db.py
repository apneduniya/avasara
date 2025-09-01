import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from alembic.config import Config
from alembic import command
from app.models.core.base import BaseOrm
from app.config.settings import config
from app.core.logging import logger

# Import all models to ensure they are registered with the metadata
from app.models.repository.opportunity import OpportunityOrm


async def init_db():
    """
    Initialize the database using Alembic migrations.
    
    This function performs the following operations:
    1. Verifies the environment is development
    2. Drops all existing tables to ensure a clean slate
    3. Runs all Alembic migrations to create the database schema
    4. Stamps the database with the current migration head
    
    Use Cases:
    - Setting up a new development environment
    - Resetting the database during testing
    - Recreating database with proper migration history
    
    Note: This function should only be used in development environments
    as it will delete all existing data.
    
    Example:
        >>> asyncio.run(init_db())
        INFO: Dropped all existing tables
        INFO: Applied all migrations
        INFO: Database initialized successfully!
    """
    # Safety check - only allow in development
    if config.ENVIRONMENT != "development":
        logger.error("This script can only be run in development environment!")
        return

    try:
        # Create engine with connection pooling and health checks
        engine = create_async_engine(
            config.get_async_database_url(),
            pool_pre_ping=True
        )

        # Drop all existing tables to ensure clean state
        async with engine.begin() as conn:
            await conn.run_sync(BaseOrm.metadata.drop_all)
            logger.info("Dropped all existing tables")

        await engine.dispose()

        # Apply all migrations using Alembic
        alembic_cfg = Config("alembic.ini")
        logger.info("Applying all migrations...")
        command.upgrade(alembic_cfg, "head")
        
        logger.info("Database initialized successfully with migrations!")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise


async def init_db_without_migrations():
    """
    Initialize the database without using migrations (legacy method).
    
    This is kept for backwards compatibility but using init_db() is recommended.
    """
    logger.warning("Using legacy initialization method. Consider using migrations instead.")
    
    # Safety check - only allow in development
    if config.ENVIRONMENT != "development":
        logger.error("This script can only be run in development environment!")
        return

    # Create engine with connection pooling and health checks
    engine = create_async_engine(
        config.get_async_database_url(),
        pool_pre_ping=True
    )

    # Drop all existing tables to ensure clean state
    async with engine.begin() as conn:
        await conn.run_sync(BaseOrm.metadata.drop_all)
        logger.info("Dropped all existing tables")

    # Create all tables based on current model definitions
    async with engine.begin() as conn:
        await conn.run_sync(BaseOrm.metadata.create_all)
        logger.info("Created all tables")

    await engine.dispose()
    logger.info("Database tables recreated successfully!")

if __name__ == "__main__":
    asyncio.run(init_db()) 