"""RabbitMQ infrastructure module."""

from infra.rabbitmq.client import (
    RabbitMQClient,
    RabbitMQMessage,
    test_rabbitmq_connection,
)

__all__ = [
    "RabbitMQClient",
    "RabbitMQMessage",
    "test_rabbitmq_connection",
]
