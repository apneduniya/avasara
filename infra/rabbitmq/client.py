import json
import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, override, cast
from collections.abc import Awaitable
from urllib.parse import urlparse, urlunparse

from aio_pika import connect_robust, Message, Exchange, Channel, Connection
from aio_pika.pool import Pool

from infra.config import Config, config
from shared.constants.timestamp import UTCDateTime, default_utc_factory

logger = logging.getLogger(__name__)

# Per-loop storage for RabbitMQ connections and pools
# This ensures each event loop gets its own connection (important for APScheduler threads)
_loop_connections: dict[int, Connection] = {}
_loop_channel_pools: dict[int, Pool[Channel]] = {}
_loop_declared_exchanges: dict[int, set[str]] = {}
_pool_lock = asyncio.Lock()


class DateTimeJSONEncoder(json.JSONEncoder):
    @override
    def default(self, o: object) -> str | object:
        if isinstance(o, UTCDateTime):
            return o.isoformat()
        return super().default(o) # pyright: ignore[reportAny]


@dataclass
class RabbitMQMessage[T: Any]:
    """RabbitMQ message structure"""
    body: T
    routing_key: str
    headers: dict[str, Any] | None = None  # pyright: ignore[reportExplicitAny]
    timestamp: UTCDateTime = field(default_factory=default_utc_factory)
    priority: int | None = None  # Priority for message (0-255), lower = lower priority


class RabbitMQClient:
    """RabbitMQ client for message queue operations"""

    def __init__(self, config_override: Config | None = None) -> None:
        self.config: Config = config_override or config

    def _mask_url(self, url: str) -> str:
        """Mask sensitive information in RabbitMQ URL for logging"""
        try:
            parsed = urlparse(url)
            if parsed.password:
                masked_netloc = parsed.netloc.replace(f":{parsed.password}@", ":***@")
                masked_parsed = parsed._replace(netloc=masked_netloc)
                return urlunparse(masked_parsed)
            return url
        except Exception:
            return url

    def _get_loop_id(self) -> int:
        """Get the current event loop's ID for per-loop connection tracking."""
        try:
            loop = asyncio.get_running_loop()
            return id(loop)
        except RuntimeError:
            raise RuntimeError("No running event loop - RabbitMQ operations require an async context")

    async def _get_connection(self) -> Connection:
        """Get or create a connection for the current event loop"""
        loop_id = self._get_loop_id()
        connection = _loop_connections.get(loop_id)
        
        if connection is None or connection.is_closed:
            async with _pool_lock:
                connection = _loop_connections.get(loop_id)
                if connection is None or connection.is_closed:
                    connection = await self._create_connection()
                    _loop_connections[loop_id] = connection
                    _loop_declared_exchanges[loop_id] = set()
                    logger.debug(f"Created RabbitMQ connection for loop {loop_id}")
        return connection

    async def _get_channel_pool(self) -> Pool[Channel]:
        """Get or create a channel pool for the current event loop"""
        loop_id = self._get_loop_id()
        pool = _loop_channel_pools.get(loop_id)
        
        if pool is None:
            async with _pool_lock:
                pool = _loop_channel_pools.get(loop_id)
                if pool is None:
                    pool = Pool(self._create_channel, max_size=10)
                    _loop_channel_pools[loop_id] = pool
                    logger.debug(f"Created RabbitMQ channel pool for loop {loop_id}")
        return pool
    
    def _get_declared_exchanges(self) -> set[str]:
        """Get the set of declared exchanges for the current loop"""
        loop_id = self._get_loop_id()
        if loop_id not in _loop_declared_exchanges:
            _loop_declared_exchanges[loop_id] = set()
        return _loop_declared_exchanges[loop_id]

    async def _create_connection(self) -> Connection:
        """Create a new robust RabbitMQ connection"""
        if self.config.RABBITMQ_URL:
            masked_url = self._mask_url(self.config.RABBITMQ_URL)
            logger.info(f"Connecting to RabbitMQ using URL: {masked_url}")
            try:
                conn = await connect_robust(self.config.RABBITMQ_URL)
                logger.debug("Successfully connected to RabbitMQ using URL")
                return cast(Connection, conn)
            except Exception as e:
                logger.error(f"Failed to connect to RabbitMQ using URL: {str(e)}")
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
                return cast(Connection, conn)
            except Exception as e:
                logger.error(f"Failed to connect to RabbitMQ at {self.config.RABBITMQ_HOST}: {str(e)}")
                raise

    async def _create_channel(self) -> Channel:
        """Create a new channel using the singleton connection"""
        connection = await self._get_connection()
        channel = await connection.channel()
        return cast(Channel, channel)

    async def publish[T: Any](self, message: RabbitMQMessage[T]) -> None:
        """Publish message to exchange, supporting message priority"""

        try:
            pool = await self._get_channel_pool()
            declared_exchanges = self._get_declared_exchanges()
            async with pool.acquire() as channel:
                # Only declare the exchange if not done for this event loop
                if self.config.RABBITMQ_EXCHANGE_NAME not in declared_exchanges:
                    await channel.declare_exchange(
                        self.config.RABBITMQ_EXCHANGE_NAME,
                        self.config.RABBITMQ_EXCHANGE_TYPE,
                        durable=True
                    )
                    declared_exchanges.add(self.config.RABBITMQ_EXCHANGE_NAME)
                
                # Get the exchange without re-declaring (ensure=False)
                exchange = await channel.get_exchange(
                    self.config.RABBITMQ_EXCHANGE_NAME,
                    ensure=False
                )
                
                # Compose the message and conditionally add priority if present
                msg_kwargs = {
                    "body": json.dumps(message.body, cls=DateTimeJSONEncoder).encode(),
                    "headers": message.headers or {},
                }
                # Only set if present and valid
                if message.priority is not None:
                    msg_kwargs["priority"] = message.priority

                await exchange.publish(
                    Message(**msg_kwargs),
                    routing_key=message.routing_key
                )
            logger.debug(f"Published message to routing_key: {message.routing_key} with priority: {message.priority}")
        except Exception as e:
            logger.error(f"Error publishing message to {message.routing_key}: {str(e)}")
            raise

    async def consume(self, queue_name: str, callback: Callable[[Any], Awaitable[None]], max_retries: int = 3) -> None:
        """Consume messages from a queue with automatic recovery and prefetch control, supporting priority queue."""
        
        # The maximum priority. For RabbitMQ, usually 10 is the default, but can be up to 255.
        queue_max_priority = self.config.RABBITMQ_QUEUE_MAX_PRIORITY

        while True:
            try:
                connection = await self._get_connection()
                declared_exchanges = self._get_declared_exchanges()
                
                # Use a dedicated channel for long-running consumption
                async with connection.channel() as channel:
                    # Set QoS (prefetch count) to ensure fair message distribution
                    await channel.set_qos(prefetch_count=10)
                    
                    # Optimized exchange declaration
                    if self.config.RABBITMQ_EXCHANGE_NAME not in declared_exchanges:
                        exchange = await channel.declare_exchange(
                            self.config.RABBITMQ_EXCHANGE_NAME,
                            self.config.RABBITMQ_EXCHANGE_TYPE,
                            durable=True
                        )
                        declared_exchanges.add(self.config.RABBITMQ_EXCHANGE_NAME)
                    else:
                        exchange = await channel.get_exchange(
                            self.config.RABBITMQ_EXCHANGE_NAME,
                            ensure=False
                        )

                    dlq_name = f"{queue_name}_dlq"
                    # Declare DLQ
                    dlq = await channel.declare_queue(dlq_name, durable=True)
                    await dlq.bind(exchange, dlq_name)

                    # Declare main queue with DLQ binding and max priority argument
                    queue = await channel.declare_queue(
                        queue_name,
                        durable=True,
                        arguments={
                            "x-dead-letter-exchange": self.config.RABBITMQ_EXCHANGE_NAME,
                            "x-dead-letter-routing-key": dlq_name,
                            "x-max-priority": queue_max_priority
                        }
                    )
                    
                    await queue.bind(exchange, queue_name)
                    logger.info(f"Started consuming from {queue_name} with max-priority {queue_max_priority}")

                    # Using queue.iterator() is robust for long-running consumers
                    async with queue.iterator() as queue_iter:
                        async for message in queue_iter:
                            try:
                                # message.process() is a context manager that automatically 
                                # acks on success and nacks on failure
                                async with message.process(requeue=True, ignore_processed=True):
                                    body = json.loads(message.body.decode())
                                    await callback(body)
                            except Exception as e:
                                logger.error(f"Error processing message from {queue_name}: {str(e)}")
                                # The context manager handles the nack, but we log the error here
                                
            except (asyncio.CancelledError, KeyboardInterrupt):
                logger.info(f"Stopped consuming from {queue_name}")
                break
            except Exception as e:
                wait_time = 5
                logger.error(f"RabbitMQ consumer loop failure for {queue_name}. Retrying in {wait_time}s... Error: {e}")
                await asyncio.sleep(wait_time)

    async def close(self) -> None:
        """Close all connections and pools for the current event loop"""
        loop_id = self._get_loop_id()
        async with _pool_lock:
            # Close channel pool for this loop
            if loop_id in _loop_channel_pools:
                try:
                    await _loop_channel_pools[loop_id].close()
                except Exception as e:
                    logger.debug(f"Error closing channel pool: {e}")
                del _loop_channel_pools[loop_id]
            
            # Close connection for this loop
            if loop_id in _loop_connections:
                try:
                    await _loop_connections[loop_id].close()
                except Exception as e:
                    logger.debug(f"Error closing connection: {e}")
                del _loop_connections[loop_id]
            
            # Clear declared exchanges for this loop
            if loop_id in _loop_declared_exchanges:
                del _loop_declared_exchanges[loop_id]
                
            logger.info("Closed RabbitMQ resources")


async def test_rabbitmq_connection(timeout: float = 5.0) -> bool:
    """Test RabbitMQ connection"""
    try:
        client = RabbitMQClient()
        connection = await asyncio.wait_for(client._create_connection(), timeout=timeout)
        if connection and not connection.is_closed:
            await connection.close()
            return True
        return False
    except Exception as e:
        logger.warning(f"RabbitMQ connection test failed: {e}")
        return False
