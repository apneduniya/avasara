"""
Prometheus metrics collection for monitoring application health and performance.
"""

import typing as t
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import logger

# Request metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total number of HTTP requests',
    ['method', 'endpoint', 'status_code']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint'],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]
)

# Error metrics
http_errors_total = Counter(
    'http_errors_total',
    'Total number of HTTP errors',
    ['method', 'endpoint', 'error_type']
)

# Database metrics
db_query_duration_seconds = Histogram(
    'db_query_duration_seconds',
    'Database query duration in seconds',
    ['query_type'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
)

db_connections_active = Gauge(
    'db_connections_active',
    'Number of active database connections',
    ['state']  # 'idle', 'active', 'overflow'
)

# RabbitMQ metrics
rabbitmq_messages_published_total = Counter(
    'rabbitmq_messages_published_total',
    'Total number of messages published to RabbitMQ',
    ['queue_name']
)

rabbitmq_messages_consumed_total = Counter(
    'rabbitmq_messages_consumed_total',
    'Total number of messages consumed from RabbitMQ',
    ['queue_name']
)

rabbitmq_message_processing_duration_seconds = Histogram(
    'rabbitmq_message_processing_duration_seconds',
    'RabbitMQ message processing duration in seconds',
    ['queue_name'],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]
)

rabbitmq_message_processing_errors_total = Counter(
    'rabbitmq_message_processing_errors_total',
    'Total number of RabbitMQ message processing errors',
    ['queue_name', 'error_type']
)

# Active connections gauge
active_connections = Gauge(
    'active_connections',
    'Number of active connections',
    ['connection_type']  # 'http', 'websocket', etc.
)

# Business metrics - Opportunities
opportunity_views_total = Counter(
    'opportunity_views_total',
    'Total number of opportunity views',
    ['opportunity_id', 'user_id', 'source']  # source: 'public', 'for-you', etc.
)

opportunity_interactions_total = Counter(
    'opportunity_interactions_total',
    'Total number of opportunity interactions (likes/dislikes)',
    ['opportunity_id', 'user_id', 'interaction_type']  # interaction_type: 'like', 'dislike'
)

opportunities_fetched_total = Counter(
    'opportunities_fetched_total',
    'Total number of opportunities fetched',
    ['endpoint', 'has_filters']  # endpoint: '/', '/for-you', has_filters: 'true', 'false'
)

# Business metrics - Users
user_onboarding_total = Counter(
    'user_onboarding_total',
    'Total number of user onboardings',
    ['status']  # status: 'success', 'failed', 'already_exists'
)

user_profile_updates_total = Counter(
    'user_profile_updates_total',
    'Total number of user profile updates',
    ['update_type']  # update_type: 'full', 'partial', 'skills', 'currency'
)

# Business metrics - Invite Codes
invite_code_created_total = Counter(
    'invite_code_created_total',
    'Total number of invite codes created',
    ['user_id']
)

invite_code_validated_total = Counter(
    'invite_code_validated_total',
    'Total number of invite code validations',
    ['status']  # status: 'valid', 'invalid'
)

invite_code_redeemed_total = Counter(
    'invite_code_redeemed_total',
    'Total number of invite codes redeemed',
    ['status']  # status: 'success', 'failed'
)

# Cache metrics
cache_hits_total = Counter(
    'cache_hits_total',
    'Total number of cache hits',
    ['cache_type', 'key_pattern']  # cache_type: 'redis', 'memory', key_pattern: 'for_you:*', etc.
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total number of cache misses',
    ['cache_type', 'key_pattern']
)

cache_operations_duration_seconds = Histogram(
    'cache_operations_duration_seconds',
    'Cache operation duration in seconds',
    ['operation', 'cache_type'],  # operation: 'get', 'set', 'delete'
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0]
)

# Background task metrics
background_tasks_total = Counter(
    'background_tasks_total',
    'Total number of background tasks',
    ['task_type', 'status']  # task_type: 'recompute', 'notification', status: 'started', 'completed', 'failed'
)

background_task_duration_seconds = Histogram(
    'background_task_duration_seconds',
    'Background task duration in seconds',
    ['task_type'],
    buckets=[1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0]
)

# Rate limiting metrics
rate_limit_hits_total = Counter(
    'rate_limit_hits_total',
    'Total number of rate limit hits',
    ['endpoint', 'limit_type']  # limit_type: 'public', 'authenticated', 'critical'
)


def track_request_metrics(method: str, endpoint: str, status_code: int, duration: float):
    """
    Track HTTP request metrics.
    
    Args:
        method: HTTP method
        endpoint: Endpoint path
        status_code: HTTP status code
        duration: Request duration in seconds
    """
    http_requests_total.labels(method=method, endpoint=endpoint, status_code=status_code).inc()
    http_request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)
    
    if status_code >= 400:
        error_type = '4xx' if 400 <= status_code < 500 else '5xx'
        http_errors_total.labels(method=method, endpoint=endpoint, error_type=error_type).inc()


def track_db_query(query_type: str, duration: float):
    """
    Track database query metrics.
    
    Args:
        query_type: Type of query (e.g., 'select', 'insert', 'update')
        duration: Query duration in seconds
    """
    db_query_duration_seconds.labels(query_type=query_type).observe(duration)


def update_db_connections(pool_size: int, checked_out: int, overflow: int):
    """
    Update database connection pool metrics.
    
    Args:
        pool_size: Current pool size
        checked_out: Number of checked out connections
        overflow: Number of overflow connections
    """
    db_connections_active.labels(state='idle').set(pool_size - checked_out)
    db_connections_active.labels(state='active').set(checked_out)
    db_connections_active.labels(state='overflow').set(overflow)


def track_rabbitmq_publish(queue_name: str):
    """Track RabbitMQ message publish"""
    rabbitmq_messages_published_total.labels(queue_name=queue_name).inc()


def track_rabbitmq_consume(queue_name: str, duration: float, success: bool = True, error_type: t.Optional[str] = None):
    """
    Track RabbitMQ message consumption.
    
    Args:
        queue_name: Name of the queue
        duration: Processing duration in seconds
        success: Whether processing was successful
        error_type: Type of error if processing failed
    """
    rabbitmq_messages_consumed_total.labels(queue_name=queue_name).inc()
    rabbitmq_message_processing_duration_seconds.labels(queue_name=queue_name).observe(duration)
    
    if not success and error_type:
        rabbitmq_message_processing_errors_total.labels(queue_name=queue_name, error_type=error_type).inc()


# Helper functions for business metrics
def track_opportunity_view(opportunity_id: str, user_id: t.Optional[str] = None, source: str = "public"):
    """Track opportunity view"""
    opportunity_views_total.labels(
        opportunity_id=opportunity_id,
        user_id=user_id or "anonymous",
        source=source
    ).inc()


def track_opportunity_interaction(opportunity_id: str, user_id: str, interaction_type: str):
    """Track opportunity interaction (like/dislike)"""
    opportunity_interactions_total.labels(
        opportunity_id=opportunity_id,
        user_id=user_id,
        interaction_type=interaction_type
    ).inc()


def track_opportunities_fetched(endpoint: str, has_filters: bool):
    """Track opportunities fetched"""
    opportunities_fetched_total.labels(
        endpoint=endpoint,
        has_filters=str(has_filters).lower()
    ).inc()


def track_user_onboarding(status: str):
    """Track user onboarding"""
    user_onboarding_total.labels(status=status).inc()


def track_user_profile_update(update_type: str):
    """Track user profile update"""
    user_profile_updates_total.labels(update_type=update_type).inc()


def track_invite_code_created(user_id: str):
    """Track invite code creation"""
    invite_code_created_total.labels(user_id=user_id).inc()


def track_invite_code_validated(status: str):
    """Track invite code validation"""
    invite_code_validated_total.labels(status=status).inc()


def track_invite_code_redeemed(status: str):
    """Track invite code redemption"""
    invite_code_redeemed_total.labels(status=status).inc()


def track_cache_hit(cache_type: str, key_pattern: str = "*"):
    """Track cache hit"""
    cache_hits_total.labels(cache_type=cache_type, key_pattern=key_pattern).inc()


def track_cache_miss(cache_type: str, key_pattern: str = "*"):
    """Track cache miss"""
    cache_misses_total.labels(cache_type=cache_type, key_pattern=key_pattern).inc()


def track_cache_operation(operation: str, cache_type: str, duration: float):
    """Track cache operation duration"""
    cache_operations_duration_seconds.labels(
        operation=operation,
        cache_type=cache_type
    ).observe(duration)


def track_background_task(task_type: str, status: str):
    """Track background task"""
    background_tasks_total.labels(task_type=task_type, status=status).inc()


def track_background_task_duration(task_type: str, duration: float):
    """Track background task duration"""
    background_task_duration_seconds.labels(task_type=task_type).observe(duration)


def track_rate_limit_hit(endpoint: str, limit_type: str):
    """Track rate limit hit"""
    rate_limit_hits_total.labels(endpoint=endpoint, limit_type=limit_type).inc()


async def metrics_endpoint(request: Request) -> Response:
    """
    Prometheus metrics endpoint.
    
    Returns metrics in Prometheus format.
    """
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

