import json
import asyncio
import logging
from typing import Any, Callable, Optional
from datetime import datetime

from aio_pika import connect_robust, Message, Exchange, Channel, Connection
from aio_pika.pool import Pool

from infra.rabbitmq.config import rabbitmq_config

logger = logging.getLogger(__name__)

_connection_pool: Optional[Pool[Connection]] = None
_channel_pool: Optional[Pool[Channel]] = None
_exchange: Optional[Exchange] = None
_pool_lock = asyncio.Lock()


class DateTimeJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


class RabbitMQClient:
    """RabbitMQ client for message queue operations"""

    def __init__(self):
        self.config = rabbitmq_config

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
            await self._get_connection_pool()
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
        if self.config.RABBITMQ_URL:
            return await connect_robust(self.config.RABBITMQ_URL)
        return await connect_robust(
            host=self.config.RABBITMQ_HOST,
            port=self.config.RABBITMQ_PORT,
            login=self.config.RABBITMQ_USERNAME,
            password=self.config.RABBITMQ_PASSWORD,
            virtualhost=self.config.RABBITMQ_VIRTUAL_HOST
        )

    async def _create_channel(self) -> Channel:
        connection = await self._get_connection()
        return await connection.channel()

    async def _get_exchange(self) -> Exchange:
        global _exchange
        if _exchange is None:
            await self._get_channel_pool()
            async with _pool_lock:
                if _exchange is None:
                    channel = await self._get_channel()
                    _exchange = await channel.declare_exchange(
                        self.config.RABBITMQ_EXCHANGE_NAME,
                        self.config.exchange_type,
                        durable=True
                    )
                    logger.debug(f"Created RabbitMQ exchange: {self.config.RABBITMQ_EXCHANGE_NAME}")
        return _exchange

    async def publish(self, routing_key: str, body: Any, headers: Optional[dict] = None) -> None:
        """Publish message to queue"""
        try:
            exchange = await self._get_exchange()
            await exchange.publish(
                Message(
                    body=json.dumps(body, cls=DateTimeJSONEncoder).encode(),
                    headers=headers or {}
                ),
                routing_key=routing_key
            )
            logger.debug(f"Published message to {routing_key}")
        except Exception as e:
            logger.error(f"Error publishing message: {e}")
            raise

    async def consume(self, queue_name: str, callback: Callable[[Any], None], max_retries: int = 3) -> None:
        """Consume messages from queue"""
        try:
            channel = await self._get_channel()
            exchange = await self._get_exchange()

            dlq_name = f"{queue_name}_dlq"
            dlq = await channel.declare_queue(dlq_name, durable=True)
            await dlq.bind(exchange, dlq_name)

            queue = await channel.declare_queue(
                queue_name,
                durable=True,
                arguments={
                    "x-dead-letter-exchange": self.config.RABBITMQ_EXCHANGE_NAME,
                    "x-dead-letter-routing-key": dlq_name,
                }
            )
            await queue.bind(exchange, queue_name)

            logger.info(f"Started consuming from queue: {queue_name}")

            async with queue.iterator() as queue_iter:
                async for message in queue_iter:
                    try:
                        retry_count = message.headers.get("x-retry-count", 0) if message.headers else 0
                        body = json.loads(message.body.decode())
                        await callback(body)
                        await message.ack()
                        logger.debug(f"Message processed from {queue_name}")
                    except Exception as e:
                        logger.error(f"Error processing message from {queue_name}: {e}", exc_info=True)
                        if retry_count < max_retries:
                            await message.nack(requeue=True)
                            logger.warning(f"Message requeued (retry {retry_count + 1}/{max_retries})")
                        else:
                            await message.nack(requeue=False)
                            logger.error(f"Message sent to DLQ: {dlq_name}")
        except Exception as e:
            logger.error(f"Error consuming messages from {queue_name}: {e}")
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
    """Test RabbitMQ connection"""
    try:
        client = RabbitMQClient()
        connection = await asyncio.wait_for(client._create_connection(), timeout=timeout)
        if connection and not connection.is_closed:
            channel = await connection.channel()
            await channel.close()
            await connection.close()
            return True
        return False
    except asyncio.TimeoutError:
        logger.warning(f"RabbitMQ connection test timed out after {timeout}s")
        return False
    except Exception as e:
        logger.warning(f"RabbitMQ connection test failed: {e}")
        return False
