"""
Middleware for request tracking and context management.
"""

import uuid
import time
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import logger, request_id_context
from infra.config import config
from app.core.metrics import track_request_metrics
from app.core.rate_limit import current_request


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware that generates a unique request ID for each request and adds it to:
    - Response headers (X-Request-ID)
    - Request state (for access in handlers)
    - Log context (for inclusion in log messages)
    Also tracks request metrics for Prometheus.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate or use existing request ID
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        
        # Store in request state for access in handlers
        request.state.request_id = request_id
        
        # Set request ID in context variable for logging
        token = request_id_context.set(request_id)
        
        # Set current request in context variable for rate limiting
        request_token = current_request.set(request)
        
        # Track request start time for metrics
        start_time = time.time()
        
        try:
            # Process request
            response = await call_next(request)
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            
            # Track request metrics if enabled
            if config.METRICS_ENABLED:
                duration = time.time() - start_time
                method = request.method
                endpoint = request.url.path
                status_code = response.status_code
                track_request_metrics(method, endpoint, status_code, duration)
            
            return response
        finally:
            # Reset context variables
            request_id_context.reset(token)
            current_request.reset(request_token)

