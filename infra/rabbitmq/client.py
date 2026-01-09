import json
import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, override, cast
from collections.abc import Awaitable
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse

from aio_pika import connect_robust, Message, Exchange, Channel, Connection
from aio_pika.pool import Pool

from infra.config import Config, config

logger = logging.getLogger(__name__)

_connection_pool: Pool[Connection] | None = None
_channel_pool: Pool[Channel] | None = None
_exchange: Exchange | None = None
_pool_lock = asyncio.Lock()


class DateTimeJSONEncoder(json.JSONEncoder):
    @override
    def default(self, o: object) -> str | object:
        if isinstance(o, datetime):
            return o.isoformat()
        return super().default(o) # pyright: ignore[reportAny]


@dataclass
class RabbitMQMessage[T: Any]:
    """RabbitMQ message structure
    
    Attributes:
        body: Message content to be JSON serialized
        routing_key: Routing key for message delivery
        headers: Optional message headers (e.g., retry count, priority)
        timestamp: Message timestamp (defaults to current UTC time)
    
    Example:
    ```
        message = RabbitMQMessage[UserCreatedEvent](
            body=UserCreatedEvent(user_id=123),
            routing_key="user.created",
            headers={"priority": "high"}
        )
        await client.publish(message)
    ```
    """
    body: T
    routing_key: str
    headers: dict[str, Any] | None = None  # pyright: ignore[reportExplicitAny]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class RabbitMQClient:
    """RabbitMQ client for message queue operations"""

    def __init__(self) -> None:
        self.config: Config = config

    def _mask_url(self, url: str) -> str:
        """Mask sensitive information in RabbitMQ URL for logging"""
        try:
            parsed = urlparse(url)
            if parsed.password:
                # Replace password with asterisks
                masked_netloc = parsed.netloc.replace(f":{parsed.password}@", ":***@")
                masked_parsed = parsed._replace(netloc=masked_netloc)
                return urlunparse(masked_parsed)
            return url
        except Exception:
            # If parsing fails, return as-is
            return url

    async def _get_connection_pool(self) -> Pool[Connection]:
        global _connection_pool
        if _connection_pool is None:
            async with _pool_lock:
                if _connection_pool is None:
                    _connection_pool = Pool(self._create_connection, max_size=5)
                    logger.debug("Created RabbitMQ connection pool")
        return _connection_pool

    async def _get_channel_pool(self) -> Pool[Channel]:
        global _channel_pool
        if _channel_pool is None:
            _ = await self._get_connection_pool()
            async with _pool_lock:
                if _channel_pool is None:
                    _channel_pool = Pool(self._create_channel, max_size=5)
                    logger.debug("Created RabbitMQ channel pool")
        return _channel_pool

    async def _get_connection(self) -> Connection:
        pool = await self._get_connection_pool()
        async with pool.acquire() as connection:
            return connection

    async def _get_channel(self) -> Channel:
        pool = await self._get_channel_pool()
        async with pool.acquire() as channel:
            return channel

    async def _create_connection(self) -> Connection:
        """Create a new RabbitMQ connection
        
        Uses RABBITMQ_URL if provided (for CloudAMQP with SSL), 
        otherwise falls back to individual connection parameters.
        """
        if self.config.RABBITMQ_URL:
            masked_url = self._mask_url(self.config.RABBITMQ_URL)
            logger.info(f"Connecting to RabbitMQ using URL: {masked_url}")
            try:
                conn = await connect_robust(self.config.RABBITMQ_URL)
                logger.debug("Successfully connected to RabbitMQ using URL")
                return cast(Connection, cast(object, conn))
            except Exception as e:
                error_msg = (
                    f"Failed to connect to RabbitMQ using URL. "
                    f"Error: {str(e)}. "
                    f"Please check your RABBITMQ_URL environment variable or ensure the server is accessible."
                )
                logger.error(error_msg)
                raise
        else:
            logger.info(f"Connecting to RabbitMQ using host: {self.config.RABBITMQ_HOST}:{self.config.RABBITMQ_PORT}")
            try:
                conn = await connect_robust(
                    host=self.config.RABBITMQ_HOST,
                    port=self.config.RABBITMQ_PORT,
                    login=self.config.RABBITMQ_USERNAME,
                    password=self.config.RABBITMQ_PASSWORD,
                    virtualhost=self.config.RABBITMQ_VIRTUAL_HOST
                )
                logger.debug(f"Successfully connected to RabbitMQ at {self.config.RABBITMQ_HOST}:{self.config.RABBITMQ_PORT}")
                return cast(Connection, cast(object, conn))
            except Exception as e:
                error_msg = (
                    f"Failed to connect to RabbitMQ at {self.config.RABBITMQ_HOST}:{self.config.RABBITMQ_PORT}. "
                    f"Error: {str(e)}. "
                    f"Please ensure RabbitMQ is running and accessible."
                )
                logger.error(error_msg)
                raise

    async def _create_channel(self) -> Channel:
        connection = await self._get_connection()
        channel = await connection.channel()
        return cast(Channel, channel)

    async def create_test_connection(self) -> Connection:
        """Create a connection for testing purposes"""
        return await self._create_connection()

    async def _get_exchange(self) -> Exchange:
        """
        Get or create the exchange. 
        Exchange is a named routing entity that receives messages from publishers and routes them to one or more queues.
        Example:
        - Publisher: Sends messages to the exchange (e.g. `user.created`)
        - Exchange: Routes messages to one or more queues (e.g. `user.created.queue`)
        - Consumer: Receives messages from a queue (e.g. `user.created.queue`)
        """
        global _exchange
        if _exchange is None:
            _ = await self._get_channel_pool()
            async with _pool_lock:
                if _exchange is None:
                    channel = await self._get_channel()
                    exchange = await channel.declare_exchange(
                        self.config.RABBITMQ_EXCHANGE_NAME,
                        self.config.RABBITMQ_EXCHANGE_TYPE,
                        durable=True
                    )
                    _exchange = cast(Exchange, exchange)
                    logger.debug(f"Created RabbitMQ exchange: {self.config.RABBITMQ_EXCHANGE_NAME}")
        assert _exchange is not None
        return _exchange

    async def publish[T: Any](self, message: RabbitMQMessage[T]) -> None:
        """Publish message to queue"""
        try:
            exchange = await self._get_exchange()
            _ = await exchange.publish(
                Message(
                    body=json.dumps(message.body, cls=DateTimeJSONEncoder).encode(),
                    headers=message.headers or {}
                ),
                routing_key=message.routing_key
            )
            logger.debug(f"Published message to routing_key: {message.routing_key}")
        except Exception as e:
            error_msg = (
                f"Error publishing message to routing_key '{message.routing_key}'. "
                f"Error: {str(e)}. "
                f"Please check that the exchange '{self.config.RABBITMQ_EXCHANGE_NAME}' exists and is accessible."
            )
            logger.error(error_msg)
            raise

    async def consume(self, queue_name: str, callback: Callable[[Any], Awaitable[None]], max_retries: int = 3) -> None:  # pyright: ignore[reportExplicitAny]
        """Consume messages from queue"""
        try:
            channel = await self._get_channel()
            exchange = await self._get_exchange()

            dlq_name = f"{queue_name}_dlq"
            
            # Try to use existing DLQ first (passive declaration)
            try:
                dlq = await channel.declare_queue(dlq_name, passive=True)
                logger.debug(f"Using existing dead letter queue: {dlq_name}")
            except Exception:
                # DLQ doesn't exist, create it
                dlq = await channel.declare_queue(dlq_name, durable=True)
                _ = await dlq.bind(exchange, dlq_name)
                logger.info(f"Created new dead letter queue: {dlq_name}")

            # Try to use existing queue first (passive declaration)
            try:
                queue = await channel.declare_queue(queue_name, passive=True)
                logger.info(f"Connected to existing queue: {queue_name}")
            except Exception:
                # Queue doesn't exist, create it with DLQ configuration
                queue = await channel.declare_queue(
                    queue_name,
                    durable=True,
                    arguments={
                        "x-dead-letter-exchange": self.config.RABBITMQ_EXCHANGE_NAME,
                        "x-dead-letter-routing-key": dlq_name,
                    }
                )
                logger.info(f"Created new queue: {queue_name} (DLQ: {dlq_name})")

            # Ensure queue is bound to exchange
            _ = await queue.bind(exchange, queue_name)
            logger.info(f"Started consuming from queue: {queue_name}")

            async with queue.iterator() as queue_iter:
                logger.info(f"⏳ Waiting for messages on queue: {queue_name}...")
                async for message in queue_iter:
                    retry_count = 0
                    try:
                        retry_count_raw = message.headers.get("x-retry-count", 0) if message.headers else 0
                        retry_count = int(retry_count_raw) if isinstance(retry_count_raw, (int, str)) else 0
                        body = json.loads(message.body.decode()) # pyright: ignore[reportAny]
                        await callback(body)
                        await message.ack()
                        logger.debug(f"Message processed successfully from {queue_name}")
                    except Exception as e:
                        error_msg = (
                            f"Error processing message from queue '{queue_name}' (retry {retry_count}/{max_retries}). "
                            f"Error: {str(e)}"
                        )
                        logger.error(error_msg, exc_info=True)
                        if retry_count < max_retries:
                            await message.nack(requeue=True)
                            warning_msg = (
                                f"Message requeued (retry {retry_count + 1}/{max_retries}) "
                                f"from queue: {queue_name}"
                            )
                            logger.warning(warning_msg)
                        else:
                            await message.nack(requeue=False)
                            error_msg = (
                                f"Message exceeded max retries ({max_retries}), "
                                f"sending to dead letter queue: {dlq_name}"
                            )
                            logger.error(error_msg)
        except Exception as e:
            error_msg = (
                f"Error consuming messages from queue '{queue_name}'. "
                f"Error: {str(e)}. "
                f"Please check that the exchange '{self.config.RABBITMQ_EXCHANGE_NAME}' exists and RabbitMQ is accessible."
            )
            logger.error(error_msg)
            raise

    async def close(self) -> None:
        """Close all connections"""
        global _connection_pool, _channel_pool, _exchange
        try:
            if _channel_pool:
                await _channel_pool.close()
                _channel_pool = None
            if _connection_pool:
                await _connection_pool.close()
                _connection_pool = None
            _exchange = None
            logger.info("Closed RabbitMQ connections")
        except Exception as e:
            logger.error(f"Error closing connections: {e}")
            raise


async def test_rabbitmq_connection(timeout: float = 5.0) -> bool:
    """Test RabbitMQ connection by creating a connection and channel.
    
    Args:
        timeout: Maximum time to wait for connection (default: 5 seconds)
    
    Returns:
        True if connection is successful, False otherwise
    """
    try:
        client = RabbitMQClient()
        connection = await asyncio.wait_for(client.create_test_connection(), timeout=timeout)
        if connection and not connection.is_closed:
            # Test if we can create a channel
            channel = await connection.channel()
            await channel.close()
            await connection.close()
            logger.debug("RabbitMQ connection test successful")
            return True
        logger.warning("RabbitMQ connection test failed: connection is closed")
        return False
    except asyncio.TimeoutError:
        warning_msg = (
            f"RabbitMQ connection test timed out after {timeout}s. "
            f"Please check that RabbitMQ is running and accessible."
        )
        logger.warning(warning_msg)
        return False
    except Exception as e:
        warning_msg = (
            f"RabbitMQ connection test failed: {str(e)}. "
            f"Please check your RabbitMQ configuration and ensure the server is accessible."
        )
        logger.warning(warning_msg)
        return False
