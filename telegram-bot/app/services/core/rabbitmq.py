import typing as t
from collections.abc import Awaitable

from infra.rabbitmq.client import RabbitMQClient, RabbitMQMessage as InfraRabbitMQMessage
from app.models.rabbitmq import RabbitMQConfig, RabbitMQMessage as BotRabbitMQMessage
from app.core.config import config as bot_config


class RabbitMQService:
    """RabbitMQ service for handling message queue operations.
    
    This service is a wrapper around the shared infra RabbitMQClient,
    maintaining backward compatibility for the Telegram Bot service.
    """

    def __init__(self, config: t.Optional[RabbitMQConfig] = None):
        """Initialize RabbitMQ service"""
        # We pass the bot_config (casted to Any to avoid type issues with different Config classes)
        # as an override to the infra client.
        self._client = RabbitMQClient(config_override=t.cast(t.Any, bot_config))

    async def publish(self, message: t.Union[BotRabbitMQMessage, InfraRabbitMQMessage]) -> None:
        """Publish a message to RabbitMQ exchange."""
        if isinstance(message, BotRabbitMQMessage):
            # Convert bot message to infra message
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
