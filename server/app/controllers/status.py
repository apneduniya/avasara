import os
from datetime import datetime

from fastapi import APIRouter
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.config.settings import config
from app.repository.core.session import check_database_connection, get_pool_status
from app.schemas.status import StatusSchema
from app.types.base import BackendAPIResponse


status_router = APIRouter()


@cbv(status_router)
class StatusController:
    def __init__(self):
        pass

    @status_router.get("/", response_model=BackendAPIResponse[StatusSchema], status_code=200)
    async def get_status(self):
        """
        Get the current status of the application.
        
        This endpoint provides health check information including:
        - Application status
        - Environment information
        - Database connection status
        - Scheduler status (if enabled)
        
        This endpoint does not require authentication and is suitable for cron job monitoring.
        """
        logger.info("Status check requested")
        
        try:
            # Check database connection
            logger.debug("Checking database connection...")
            db_available = await check_database_connection()
            
            # Get connection pool status
            pool_status = await get_pool_status()
            
            database_status = {
                "connected": db_available,
                "status": "healthy" if db_available else "unhealthy",
                "pool": pool_status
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
            overall_status = "healthy" if db_available else "degraded"
            
            status_data = StatusSchema(
                status=overall_status,
                environment=config.ENVIRONMENT,
                version=config.PROJECT_VERSION,
                timestamp=datetime.utcnow(),
                database=database_status,
                scheduler=scheduler_status
            )
            
            logger.info(f"Status check completed - Status: {overall_status}, DB: {db_available}")
            
            return BackendAPIResponse[StatusSchema](
                success=True,
                message="Status retrieved successfully",
                data=status_data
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
                scheduler=None
            )
            
            return BackendAPIResponse[StatusSchema](
                success=False,
                message=f"Error retrieving status: {e}",
                data=status_data
            )
