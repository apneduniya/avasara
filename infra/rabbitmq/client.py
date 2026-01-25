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

# Per-loop and per-config storage for RabbitMQ connections and pools
# Indexed by (loop_id, config_id) to support multiple loops and different configurations
_loop_connections: dict[tuple[int, int], Connection] = {}
_loop_channel_pools: dict[tuple[int, int], Pool[Channel]] = {}
_loop_declared_exchanges: dict[tuple[int, int], set[str]] = {}
_loop_locks: dict[int, asyncio.Lock] = {}

# Connection settings for stability
RABBITMQ_HEARTBEAT = 60
RABBITMQ_TIMEOUT = 30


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

    def _get_loop_lock(self) -> asyncio.Lock:
        """Get or create an asyncio.Lock for the current event loop."""
        loop_id = self._get_loop_id()
        if loop_id not in _loop_locks:
            _loop_locks[loop_id] = asyncio.Lock()
        return _loop_locks[loop_id]

    def _get_storage_key(self) -> tuple[int, int]:
        """Get a unique key for the current loop and configuration."""
        return self._get_loop_id(), id(self.config)

    async def _get_connection(self) -> Connection:
        """Get or create a connection for the current event loop and config."""
        key = self._get_storage_key()
        connection = _loop_connections.get(key)
        
        if connection is None or connection.is_closed:
            async with self._get_loop_lock():
                connection = _loop_connections.get(key)
                if connection is None or connection.is_closed:
                    connection = await self._create_connection()
                    _loop_connections[key] = connection
                    _loop_declared_exchanges[key] = set()
                    logger.debug(f"Created RabbitMQ connection for loop {key[0]} and config {key[1]}")
        return connection

    async def _get_channel_pool(self) -> Pool[Channel]:
        """Get or create a channel pool for the current event loop and config."""
        key = self._get_storage_key()
        pool = _loop_channel_pools.get(key)
        
        if pool is None:
            async with self._get_loop_lock():
                pool = _loop_channel_pools.get(key)
                if pool is None:
                    pool = Pool(self._create_channel, max_size=10)
                    _loop_channel_pools[key] = pool
                    logger.debug(f"Created RabbitMQ channel pool for loop {key[0]} and config {key[1]}")
        return pool
    
    def _get_declared_exchanges(self) -> set[str]:
        """Get the set of declared exchanges for the current loop and config."""
        key = self._get_storage_key()
        if key not in _loop_declared_exchanges:
            _loop_declared_exchanges[key] = set()
        return _loop_declared_exchanges[key]

    async def _create_connection(self) -> Connection:
        """Create a new robust RabbitMQ connection"""
        if self.config.RABBITMQ_URL:
            masked_url = self._mask_url(self.config.RABBITMQ_URL)
            logger.info(f"Connecting to RabbitMQ using URL: {masked_url}")
            try:
                conn = await connect_robust(
                    self.config.RABBITMQ_URL,
                    heartbeat=RABBITMQ_HEARTBEAT,
                    timeout=RABBITMQ_TIMEOUT,
                )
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
                    virtualhost=self.config.RABBITMQ_VIRTUAL_HOST,
                    heartbeat=RABBITMQ_HEARTBEAT,
                    timeout=RABBITMQ_TIMEOUT,
                )
                logger.debug(f"Successfully connected to RabbitMQ at {self.config.RABBITMQ_HOST}:{self.config.RABBITMQ_PORT}")
                return cast(Connection, conn)
            except Exception as e:
                logger.error(f"Failed to connect to RabbitMQ at {self.config.RABBITMQ_HOST}: {str(e)}")
                raise

    async def _create_channel(self) -> Channel:
        """Create a new channel using the singleton connection"""
        connection = await self._get_connection()
        
        # Robustness: ensure connection transport is active before opening channel
        # This helps avoid 'No active transport in channel' error during restoration
        if not connection.connected.is_set():
            logger.debug("Waiting for connection to be ready before creating channel...")
            try:
                await asyncio.wait_for(connection.connected.wait(), timeout=10)
            except asyncio.TimeoutError:
                logger.warning("Timeout waiting for connection to become ready")
                
        channel = await connection.channel()
        return cast(Channel, channel)

    async def publish[T: Any](self, message: RabbitMQMessage[T]) -> None:
        """Publish message to exchange, supporting message priority and metadata."""

        try:
            pool = await self._get_channel_pool()
            declared_exchanges = self._get_declared_exchanges()
            async with pool.acquire() as channel:
                # Only declare the exchange if not done for this event loop/config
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
                
                # Compose the message with metadata
                msg_kwargs = {
                    "body": json.dumps(message.body, cls=DateTimeJSONEncoder).encode(),
                    "headers": message.headers or {},
                    "timestamp": message.timestamp,
                }
                
                # Add priority if present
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
        """Consume messages from a queue with automatic recovery and prefetch control."""
        
        queue_max_priority = self.config.RABBITMQ_QUEUE_MAX_PRIORITY
        # Use configurable prefetch count if available, otherwise default to 10
        prefetch_count = getattr(self.config, "RABBITMQ_PREFETCH_COUNT", 10)

        while True:
            try:
                connection = await self._get_connection()
                declared_exchanges = self._get_declared_exchanges()
                
                # Use a dedicated channel for long-running consumption
                async with connection.channel() as channel:
                    # Set QoS (prefetch count) to ensure fair message distribution
                    await channel.set_qos(prefetch_count=prefetch_count)
                    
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
                    logger.info(f"Started consuming from {queue_name} (prefetch: {prefetch_count}, max-priority: {queue_max_priority})")

                    # Using queue.iterator() is robust for long-running consumers
                    async with queue.iterator() as queue_iter:
                        async for message in queue_iter:
                            try:
                                # CRITICAL: requeue=False ensures that failures move to DLQ instead of infinite retry loops
                                # ignore_processed=True prevents errors if message was already acknowledged
                                async with message.process(requeue=False, ignore_processed=True):
                                    body = json.loads(message.body.decode())
                                    await callback(body)
                            except Exception as e:
                                logger.error(f"Error processing message from {queue_name}: {str(e)}", exc_info=True)
                                # Context manager automatically NACKs with requeue=False
                                
            except (asyncio.CancelledError, KeyboardInterrupt):
                logger.info(f"Stopped consuming from {queue_name}")
                break
            except Exception as e:
                wait_time = 5
                logger.error(f"RabbitMQ consumer loop failure for {queue_name}. Retrying in {wait_time}s... Error: {e}")
                await asyncio.sleep(wait_time)

    async def close(self) -> None:
        """Close all connections and pools for the current event loop and config"""
        key = self._get_storage_key()
        lock = self._get_loop_lock()
        
        async with lock:
            # Close channel pool for this loop/config
            if key in _loop_channel_pools:
                try:
                    await _loop_channel_pools[key].close()
                except Exception as e:
                    logger.debug(f"Error closing channel pool: {e}")
                del _loop_channel_pools[key]
            
            # Close connection for this loop/config
            if key in _loop_connections:
                try:
                    await _loop_connections[key].close()
                except Exception as e:
                    logger.debug(f"Error closing connection: {e}")
                del _loop_connections[key]
            
            # Clear declared exchanges for this loop/config
            if key in _loop_declared_exchanges:
                del _loop_declared_exchanges[key]
                
            # Clean up the lock if no more connections for this loop
            loop_id = key[0]
            # Check if any other configs are using this loop
            if not any(k[0] == loop_id for k in _loop_connections):
                if loop_id in _loop_locks:
                    del _loop_locks[loop_id]
                
            logger.info(f"Closed RabbitMQ resources for loop {key[0]} and config {key[1]}")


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
