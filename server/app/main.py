from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from httpx import HTTPError
from pydantic import ValidationError
from starlette.exceptions import HTTPException

import sentry_sdk

from app.config import exception_config as exh
from app.config.settings import config
from app.core.logging import logger
from app.repository.core.session import check_database_connection
from app.service.scheduler.manager import SchedulerManager
from app.service.scheduler.resource_hub_scheduler import ResourceHubScheduler
from app.service.platforms.superteam.superteam_bounty_listing import SuperteamBountyListingResourceHub
from app.service.platforms.luma.luma_calendar import LumaCalendarResourceHub
from app.service.platforms.karma.karma_grants import KarmaGrantsResourceHub

from app.controllers.chat import chat_router
from app.controllers.agent import agent_router
from app.controllers.users_profile import users_profile_router
from app.controllers.opportunity import opportunity_router
from app.controllers.invite_code import invite_code_router
from app.controllers.status import status_router
from app.controllers.stats import stats_router


if config.SENTRY_ENABLED:
    logger.info(f"🔍 Sentry Enabled | Environment: {config.ENVIRONMENT}")
    sentry_sdk.init(
        dsn=config.SENTRY_DSN,
        # Add data like request headers and IP for users,
        # see https://docs.sentry.io/platforms/python/data-management/data-collected/ for more info
        send_default_pii=True,
        # Enable sending logs to Sentry
        enable_logs=True,
        # Set traces_sample_rate to 1.0 to capture 100%
        # of transactions for tracing.
        traces_sample_rate=1.0,
        # Set profile_session_sample_rate to 1.0 to profile 100%
        # of profile sessions.
        profile_session_sample_rate=1.0,
        # Set profile_lifecycle to "trace" to automatically
        # run the profiler on when there is an active transaction
        profile_lifecycle="trace",
        environment=config.ENVIRONMENT,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Check if scheduler should be enabled and if this is the designated worker
    import os
    worker_id = os.getenv("WORKER_ID", "0")
    scheduler_enabled = config.APSCHEDULER_ENABLED and worker_id == config.APSCHEDULER_WORKER_ID
    
    if scheduler_enabled:
        # Check database connection before starting schedulers
        logger.info(f"🔌 Checking Database | Worker: {worker_id}")
        db_available = await check_database_connection()
        
        if not db_available:
            logger.error(
                f"❌ Database Unavailable | Worker: {worker_id} | "
                f"Status: Schedulers disabled | Action: Check PostgreSQL connection"
            )
        else:
            logger.info(f"✅ Database Connected | Worker: {worker_id}")
            
            # Initialize schedulers
            logger.info(f"⏰ Initializing Schedulers | Worker: {worker_id}")
            
            # Create scheduler manager
            scheduler_manager = SchedulerManager()
            
            # Initialize and configure resource hub scheduler
            resource_scheduler = ResourceHubScheduler()
            resource_scheduler.register_resource_hub(SuperteamBountyListingResourceHub)
            resource_scheduler.register_resource_hub(LumaCalendarResourceHub)
            resource_scheduler.register_resource_hub(KarmaGrantsResourceHub)
            scheduler_manager.register_scheduler(resource_scheduler)
            
            # Create and start all schedules
            logger.info("⏰ Creating Job Schedules...")
            scheduler_manager.create_all_schedules()
            
            logger.info("▶️  Starting Schedulers...")
            scheduler_manager.start_all()
        
        logger.info(f"🚀 SERVER STARTING | Environment: {config.ENVIRONMENT} | Worker: {worker_id}")
    else:
        logger.info(
            f"⏸️  Schedulers Disabled | Worker: {worker_id} | "
            f"Designated worker: {config.APSCHEDULER_WORKER_ID} | Status: API-only mode"
        )
        logger.info(f"🚀 SERVER STARTING | Environment: {config.ENVIRONMENT} | Worker: {worker_id}")
    
    yield

    # Shut Down Event
    if scheduler_enabled:
        logger.info("⏹️  Shutting Down Schedulers...")
        scheduler_manager.shutdown_all()
    
    # Close Redis connections
    from app.utils.redis import close_redis
    await close_redis()
    
    logger.info("👋 SERVER SHUTDOWN COMPLETE")


def create_application() -> FastAPI:
    logger.info("Creating FastAPI application...")
    app = FastAPI(
        title=config.PROJECT_NAME,
        description=config.PROJECT_DESCRIPTION,
        version=config.PROJECT_VERSION,
        lifespan=lifespan
    )

    if config.ENVIRONMENT == "production":
        app.openapi_url = None
        app.docs_url = None
        app.redoc_url = None

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.ORIGINS,
        allow_credentials=config.ALLOWED_CREDENTIALS,
        allow_methods=config.ALLOWED_METHODS,
        allow_headers=config.ALLOWED_HEADERS,
    )

    logger.info("Adding exception handlers...")

    #  I N C L U D E   E X C E P T I O N   H A N D L E R S

    app.add_exception_handler(RequestValidationError, exh.req_validation_handler)
    app.add_exception_handler(ValidationError, exh.validation_handler)
    app.add_exception_handler(AttributeError, exh.attribute_error_handler)

    app.add_exception_handler(HTTPError, exh.http_error_handler)
    app.add_exception_handler(HTTPException, exh.http_exception_handler)

    logger.info("Including routers...")

    #  I N C L U D E   R O U T E S 

    app.include_router(status_router, prefix="/status", tags=["status"])
    app.include_router(stats_router, prefix="/stats", tags=["stats"])
    app.include_router(opportunity_router, prefix="/opportunities", tags=["opportunities"])
    app.include_router(chat_router, prefix="/chat", tags=["chat"])
    app.include_router(agent_router, prefix="/agent", tags=["agent"])
    app.include_router(users_profile_router, prefix="/users", tags=["users"])
    app.include_router(invite_code_router, prefix="/invite-codes", tags=["invite-codes"])

    logger.info("Application setup complete")
    return app


if __name__ == "__main__":
    import uvicorn

    logger.info("Starting server with uvicorn...")
    uvicorn.run(
        "app.main:create_application",
        factory=True,
        log_level=config.LOG_LEVEL.lower(),
        access_log=True,
        reload=True,  # has to be false for tracing to work
    )

