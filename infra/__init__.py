"""
Infrastructure adapters for Avasara.

This module provides centralized access to all infrastructure components:
- PostgreSQL database connections
- RabbitMQ message queue client
- Redis cache client

All services should import infrastructure dependencies from here.
"""

from infra.postgres import (
    get_db_session,
    get_db,
    get_pool_status,
    check_database_connection,
    shutdown as shutdown_db,
    engine,
    sessionmaker,
)
from infra.rabbitmq import RabbitMQClient, test_rabbitmq_connection, RabbitMQMessage
from infra.redis_client import get_redis_client, close_redis, test_redis_connection
from infra.config import config, Config
from infra.scheduler import SchedulerManager
from infra.scheduler.base import BaseScheduler
from infra.monitoring import DiscordWebhookClient
from infra.geoapify import GeoapifyClient, geoapify_client

__all__ = [
    # PostgreSQL
    "get_db_session",
    "get_db",
    "get_pool_status",
    "check_database_connection",
    "shutdown_db",
    "engine",
    "sessionmaker",
    # RabbitMQ
    "RabbitMQClient",
    "RabbitMQMessage",
    "test_rabbitmq_connection",
    # Redis
    "get_redis_client",
    "close_redis",
    "test_redis_connection",
    # Config
    "config",
    "Config",
    # Scheduler
    "SchedulerManager",
    "BaseScheduler",
    # Monitoring
    "DiscordWebhookClient",
    # Geoapify
    "GeoapifyClient",
    "geoapify_client",
]
