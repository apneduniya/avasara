import os
import time
from datetime import datetime

from fastapi import APIRouter
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.config.settings import config
from app.repository.core.session import check_database_connection, get_pool_status
from app.utils.redis import test_redis_connection
from app.service.core.rabbitmq import test_rabbitmq_connection
from app.schemas.status import StatusSchema
from app.type_defs.base import BackendAPIResponse


status_router = APIRouter()


@cbv(status_router)
class StatusController:
    def __init__(self):
        pass

    @status_router.get("/health", response_model=dict, status_code=200)
    async def health_check(self):
        """
        Lightweight health check endpoint for load balancers and Kubernetes.
        
        Returns 200 if the service is healthy, 503 if unhealthy.
        This endpoint is optimized for speed and should not perform expensive checks.
        """
        start_time = time.time()
        
        # Quick database check (most critical)
        db_healthy = await check_database_connection()
        
        response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        if db_healthy:
            return {
                "status": "healthy",
                "timestamp": datetime.utcnow().isoformat(),
                "response_time_ms": round(response_time, 2)
            }
        else:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=503,
                detail={
                    "status": "unhealthy",
                    "timestamp": datetime.utcnow().isoformat(),
                    "response_time_ms": round(response_time, 2),
                    "reason": "Database connection failed"
                }
            )

    @status_router.get("/", response_model=BackendAPIResponse[StatusSchema], status_code=200)
    async def get_status(self):
        """
        Get the current status of the application.
        
        This endpoint provides health check information including:
        - Application status
        - Environment information
        - Database connection status
        - Redis connection status
        - RabbitMQ connection status
        - Scheduler status (if enabled)
        
        This endpoint does not require authentication and is suitable for cron job monitoring.
        """
        logger.info("Status check requested")
        start_time = time.time()
        
        try:
            # Check database connection with timing
            logger.debug("Checking database connection...")
            db_start = time.time()
            db_available = await check_database_connection()
            db_response_time = (time.time() - db_start) * 1000
            
            # Get connection pool status
            pool_status = await get_pool_status()
            
            database_status = {
                "connected": db_available,
                "status": "healthy" if db_available else "unhealthy",
                "pool": pool_status,
                "response_time_ms": round(db_response_time, 2)
            }
            
            # Check Redis connection with timing
            logger.debug("Checking Redis connection...")
            redis_start = time.time()
            redis_available = await test_redis_connection()
            redis_response_time = (time.time() - redis_start) * 1000
            redis_status = {
                "connected": redis_available,
                "status": "healthy" if redis_available else "unavailable",
                "configured": bool(config.REDIS_URL),
                "response_time_ms": round(redis_response_time, 2)
            }
            
            # Check RabbitMQ connection with timing
            logger.debug("Checking RabbitMQ connection...")
            rabbitmq_start = time.time()
            rabbitmq_available = await test_rabbitmq_connection()
            rabbitmq_response_time = (time.time() - rabbitmq_start) * 1000
            rabbitmq_status = {
                "connected": rabbitmq_available,
                "status": "healthy" if rabbitmq_available else "unavailable",
                "configured": bool(config.RABBITMQ_URL or config.RABBITMQ_HOST),
                "response_time_ms": round(rabbitmq_response_time, 2)
            }
            
            # Check scheduler status if enabled
            scheduler_status = None
            if config.APSCHEDULER_ENABLED:
                worker_id = os.getenv("WORKER_ID", "0")
                scheduler_enabled = worker_id == config.APSCHEDULER_WORKER_ID
                scheduler_status = {
                    "enabled": config.APSCHEDULER_ENABLED,
                    "worker_id": worker_id,
                    "scheduler_worker_id": config.APSCHEDULER_WORKER_ID,
                    "running_on_this_worker": scheduler_enabled
                }
            
            # Determine overall status
            # Redis and RabbitMQ are optional (graceful degradation), so only DB affects overall status
            overall_status = "healthy" if db_available else "degraded"
            
            total_response_time = (time.time() - start_time) * 1000
            
            status_data = StatusSchema(
                status=overall_status,
                environment=config.ENVIRONMENT,
                version=config.PROJECT_VERSION,
                timestamp=datetime.utcnow(),
                database=database_status,
                redis=redis_status,
                rabbitmq=rabbitmq_status,
                scheduler=scheduler_status
            )
            
            # Add response time to status data
            status_dict = status_data.model_dump()
            status_dict["response_time_ms"] = round(total_response_time, 2)
            
            logger.info(
                f"Status check completed - Status: {overall_status}, "
                f"DB: {db_available}, Redis: {redis_available}, RabbitMQ: {rabbitmq_available}, "
                f"Total time: {total_response_time:.2f}ms"
            )
            
            return BackendAPIResponse[dict](
                success=True,
                message="Status retrieved successfully",
                data=status_dict
            )
        except Exception as e:
            logger.error(f"Error checking status: {e}", exc_info=True)
            
            # Return error status but still provide basic info
            status_data = StatusSchema(
                status="error",
                environment=config.ENVIRONMENT,
                version=config.PROJECT_VERSION,
                timestamp=datetime.utcnow(),
                database={
                    "connected": False,
                    "status": "error",
                    "error": str(e)
                },
                redis={
                    "connected": False,
                    "status": "unknown",
                    "configured": bool(config.REDIS_URL)
                },
                rabbitmq={
                    "connected": False,
                    "status": "unknown",
                    "configured": bool(config.RABBITMQ_URL or config.RABBITMQ_HOST)
                },
                scheduler=None
            )
            
            return BackendAPIResponse[StatusSchema](
                success=False,
                message=f"Error retrieving status: {e}",
                data=status_data
            )
