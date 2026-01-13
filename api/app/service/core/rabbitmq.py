import typing as t
from collections.abc import Awaitable

from infra.rabbitmq.client import RabbitMQClient, RabbitMQMessage as InfraRabbitMQMessage
from shared.schemas.rabbitmq import RabbitMQConfig, RabbitMQMessage as SharedRabbitMQMessage


class RabbitMQService:
    """RabbitMQ service for handling message queue operations.
    
    This service is a wrapper around the shared infra RabbitMQClient,
    maintaining backward compatibility for the API service.
    """

    def __init__(self, config: t.Optional[RabbitMQConfig] = None):
        """Initialize RabbitMQ service"""
        self._client = RabbitMQClient()

    async def publish(self, message: t.Union[SharedRabbitMQMessage, InfraRabbitMQMessage]) -> None:
        """Publish a message to RabbitMQ exchange."""
        if isinstance(message, SharedRabbitMQMessage):
            # Convert shared message to infra message if needed
            kwargs = {
                "body": message.body,
                "routing_key": message.routing_key,
                "headers": message.headers,
            }
            if message.timestamp:
                kwargs["timestamp"] = message.timestamp
            
            infra_message = InfraRabbitMQMessage(**kwargs)
            await self._client.publish(infra_message)
        else:
            await self._client.publish(message)

    async def consume(self, queue_name: str, callback: t.Callable[[t.Any], Awaitable[None]], max_retries: int = 3) -> None:
        """Consume messages from a RabbitMQ queue."""
        await self._client.consume(queue_name, callback, max_retries)

    async def close(self) -> None:
        """Close RabbitMQ connections."""
        await self._client.close()


async def test_rabbitmq_connection(timeout: float = 5.0) -> bool:
    """Test RabbitMQ connection."""
    from infra.rabbitmq.client import test_rabbitmq_connection as infra_test
    return await infra_test(timeout)
