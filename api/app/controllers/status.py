import os
import time
import asyncio
from typing import Any
from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from infra.config import config
from infra.postgres import check_database_connection, get_pool_status
from infra.redis_client.client import test_redis_connection, get_service_heartbeat
from app.service.core.rabbitmq import test_rabbitmq_connection
from shared.schemas.status import StatusSchema
from app.type_defs.base import BackendAPIResponse


status_router = APIRouter()


@cbv(status_router)
class StatusController:
    def __init__(self):
        pass

    @status_router.get("/health", response_model=dict[str, Any], status_code=200)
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
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "response_time_ms": round(response_time, 2)
            }
        else:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=503,
                detail={
                    "status": "unhealthy",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "response_time_ms": round(response_time, 2),
                    "reason": "Database connection failed"
                }
            )

    @status_router.get("/", response_model=BackendAPIResponse[StatusSchema], status_code=200)
    async def get_status(self):
        """Get current application status."""
        logger.info("Status check requested")
        start_time = time.time()
        
        try:
            # Core infrastructure checks (optimized)
            # Parallelize connection checks
            results = await asyncio.gather(
                check_database_connection(),
                get_pool_status(),
                test_redis_connection(),
                test_rabbitmq_connection(),
                return_exceptions=True
            )
            
            db_available = results[0] if not isinstance(results[0], BaseException) else False
            pool_status = results[1] if not isinstance(results[1], BaseException) else {}
            redis_available = results[2] if not isinstance(results[2], BaseException) else False
            rabbitmq_available = results[3] if not isinstance(results[3], BaseException) else False
            
            database_status = {"connected": db_available, "status": "healthy" if db_available else "unhealthy", "pool": pool_status}
            redis_status = {"connected": redis_available, "status": "healthy" if redis_available else "unavailable"}
            rabbitmq_status = {"connected": rabbitmq_available, "status": "healthy" if rabbitmq_available else "unavailable"}
            
            # 2. Background Workers Health (Application Logic)
            bg_services = ["background-tasks", "notifier", "scraper", "ranker"]
            bg_workers_health = {}
            stale_threshold = 60 # Application rule: 60s is stale
            
            for service in bg_services:
                status = {
                    "status": "unavailable",
                    "last_seen": None,
                    "healthy": False,
                    "service": service
                }
                
                last_seen = await get_service_heartbeat(service)
                if last_seen:
                    status["last_seen"] = last_seen
                    last_seen_dt = datetime.fromisoformat(last_seen)
                    time_diff = (datetime.now(timezone.utc) - last_seen_dt).total_seconds()
                    
                    if time_diff < stale_threshold:
                        status["status"] = "healthy"
                        status["healthy"] = True
                    else:
                        status["status"] = "stale"
                
                bg_workers_health[service] = status
            
            # 3. Scheduler Status
            scheduler_status = None
            if config.APSCHEDULER_ENABLED:
                worker_id = os.getenv("WORKER_ID", "0")
                scheduler_status = {
                    "enabled": True,
                    "running_on_this_worker": worker_id == config.APSCHEDULER_WORKER_ID
                }
            
            # 4. Overall Health Determination
            # Critical services: Database + Background Tasks
            # Note: We can be more granular here based on environment
            is_bg_healthy = bg_workers_health.get("background-tasks", {}).get("healthy", False)
            
            if not db_available:
                overall_status = "unhealthy"
            elif not is_bg_healthy:
                overall_status = "degraded"
            else:
                overall_status = "healthy"
            
            total_response_time = (time.time() - start_time) * 1000
            
            status_data = StatusSchema(
                status=overall_status,
                environment=config.ENVIRONMENT,
                version=config.PROJECT_VERSION,
                timestamp=datetime.now(timezone.utc),
                database=database_status,
                redis=redis_status,
                rabbitmq=rabbitmq_status,
                scheduler=scheduler_status,
                background_workers=bg_workers_health
            )
            
            return BackendAPIResponse[dict[str, Any]](
                success=True,
                message="Status retrieved successfully",
                data={
                    **status_data.model_dump(),
                    "response_time_ms": round(total_response_time, 2)
                }
            )
        except Exception as e:
            logger.error(f"Error checking status: {e}", exc_info=True)
            return BackendAPIResponse[dict[str, Any]](
                success=False,
                message=f"Error retrieving status: {str(e)}",
                data={"status": "error"}
            )
