from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from httpx import HTTPError
from pydantic import ValidationError
from starlette.exceptions import HTTPException
import sentry_sdk

from app import exception_config as exh
from infra.config import config
from app.core.logging import logger
from app.core.middleware import RequestIDMiddleware
from app.core.rate_limit import setup_rate_limiting
from app.core.metrics import metrics_endpoint, update_db_connections
from infra.postgres import check_database_connection, get_pool_status
from infra.rabbitmq import RabbitMQClient
from infra.redis_client import close_redis

from app.controllers.users_profile import users_profile_router
from app.controllers.opportunity import opportunity_router
from app.controllers.invite_code import invite_code_router
from app.controllers.status import status_router
from app.controllers.stats import stats_router
from app.controllers.notification import notification_router
from app.controllers.whatsapp_webhook import whatsapp_webhook_router


if config.SENTRY_ENABLED:
    logger.info(f"🔍 Sentry Enabled | Environment: {config.ENVIRONMENT}")
    sentry_sdk.init(
        dsn=config.SENTRY_DSN,
        send_default_pii=True,
        enable_logs=True,
        traces_sample_rate=1.0,
        profile_session_sample_rate=1.0,
        profile_lifecycle="trace",
        environment=config.ENVIRONMENT,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """API Service Lifecycle - No schedulers, only HTTP handling"""
    logger.info(f"🚀 API SERVICE STARTING | Environment: {config.ENVIRONMENT}")
    
    # Check database connection
    logger.info("🔌 Checking Database Connection")
    db_available = await check_database_connection()
    
    if not db_available:
        logger.error("❌ Database Unavailable | Action: Check PostgreSQL connection")
    else:
        logger.info("✅ Database Connected")
    
    # Start metrics update task if enabled
    if config.METRICS_ENABLED:
        import asyncio
        logger.info("📊 Starting metrics update task")
        # Metrics task removed - update_db_connections requires pool metrics
    
    yield

    # Graceful shutdown
    logger.info("🛑 API SERVICE SHUTTING DOWN")
    
    import asyncio
    try:
        logger.info("⏳ Waiting for in-flight requests...")
        await asyncio.wait_for(asyncio.sleep(2), timeout=5.0)
    except asyncio.TimeoutError:
        logger.warning("⏰ Shutdown timeout reached")
    
    # Close RabbitMQ
    logger.info("🐰 Closing RabbitMQ connections")
    try:
        rabbitmq = RabbitMQClient()
        await rabbitmq.close()
        logger.info("✅ RabbitMQ closed")
    except Exception as e:
        logger.warning(f"⚠️ Error closing RabbitMQ: {e}")
    
    # Close Redis
    logger.info("🔴 Closing Redis connections")
    try:
        await close_redis()
        logger.info("✅ Redis closed")
    except Exception as e:
        logger.warning(f"⚠️ Error closing Redis: {e}")
    
    # Close database
    logger.info("🗄️ Closing database connections")
    try:
        from infra.postgres import shutdown as shutdown_db
        await shutdown_db()
        logger.info("✅ Database closed")
    except Exception as e:
        logger.warning(f"⚠️ Error closing database: {e}")
    
    # Cancel metrics task
    if hasattr(app.state, 'metrics_task'):
        logger.info("📊 Cancelling metrics task")
        try:
            app.state.metrics_task.cancel()
            await app.state.metrics_task
        except Exception:
            pass
    
    logger.info("👋 API SERVICE SHUTDOWN COMPLETE")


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

    # Middleware
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.ORIGINS,
        allow_credentials=config.ALLOWED_CREDENTIALS,
        allow_methods=config.ALLOWED_METHODS,
        allow_headers=config.ALLOWED_HEADERS,
    )

    # Exception handlers
    app.add_exception_handler(RequestValidationError, exh.req_validation_handler)
    app.add_exception_handler(ValidationError, exh.validation_handler)
    app.add_exception_handler(AttributeError, exh.attribute_error_handler)
    app.add_exception_handler(HTTPError, exh.http_error_handler)
    app.add_exception_handler(HTTPException, exh.http_exception_handler)

    # Rate limiting
    setup_rate_limiting(app)

    # Routes
    app.include_router(users_profile_router, prefix="/users", tags=["users"])
    app.include_router(opportunity_router, prefix="/opportunities", tags=["opportunities"])
    app.include_router(invite_code_router, prefix="/invite-codes", tags=["invite-codes"])
    app.include_router(status_router, prefix="/status", tags=["status"])
    app.include_router(stats_router, prefix="/stats", tags=["stats"])
    app.include_router(notification_router, prefix="/notifications", tags=["notifications"])
    app.include_router(whatsapp_webhook_router, prefix="/webhooks/whatsapp", tags=["webhooks"])

    # Metrics
    app.add_route("/metrics", metrics_endpoint)

    logger.info("✅ FastAPI application created")
    return app


app = create_application()


@app.get("/")
async def root():
    return {
        "service": "avasara-api",
        "version": config.PROJECT_VERSION,
        "status": "healthy"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:create_application", factory=True, host="0.0.0.0", port=8000, reload=True)
