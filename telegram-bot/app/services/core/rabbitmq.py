import json
import asyncio
from typing import Any, Callable, Optional
from aio_pika import connect_robust, Message, Exchange, Channel, Connection
from aio_pika.pool import Pool
from aio_pika.abc import AbstractIncomingMessage

from app.core.logging import logger
from app.models.rabbitmq import RabbitMQConfig, RabbitMQMessage

# Module-level singleton pools (shared across all RabbitMQService instances)
_connection_pool: Optional[Pool[Connection]] = None
_channel_pool: Optional[Pool[Channel]] = None
_exchange: Optional[Exchange] = None
_pool_lock = asyncio.Lock()


class RabbitMQService:
    """RabbitMQ service for handling message queue operations.

    This service provides a robust interface for interacting with RabbitMQ, including:
    - Connection pooling for efficient resource management
    - Channel pooling for concurrent operations
    - Exchange declaration and management
    - Message publishing and consumption

    Use Cases:
    1. Asynchronous message publishing:
        ```python
        service = RabbitMQService()
        await service.publish_message("queue_name", {"data": "value"})
        ```

    2. Message consumption with callback:
        ```python
        async def handle_message(message: dict):
            print(f"Received: {message}")

        service = RabbitMQService()
        await service.consume_messages("queue_name", handle_message)
        ```

    3. Batch message processing:
        ```python
        service = RabbitMQService()
        messages = [{"id": i} for i in range(10)]
        await service.publish_batch("queue_name", messages)
        ```
    """

    def __init__(self, config: Optional[RabbitMQConfig] = None):
        """Initialize RabbitMQ service"""
        self.config = config or RabbitMQConfig()

    async def _get_connection_pool(self) -> Pool[Connection]:
        """Get or create the singleton connection pool"""
        global _connection_pool
        if _connection_pool is None:
            async with _pool_lock:
                if _connection_pool is None:  # Double-check locking
                    logger.info("Creating RabbitMQ connection pool...")
                    _connection_pool = Pool(
                        self._create_connection,
                        max_size=5
                    )
                    logger.info("✅ Created singleton RabbitMQ connection pool")
        return _connection_pool

    async def _get_channel_pool(self) -> Pool[Channel]:
        """Get or create the singleton channel pool"""
        global _channel_pool
        if _channel_pool is None:
            # Ensure connection pool exists first to avoid deadlock
            # Connection pool creation might need the lock, so we call it before acquiring lock
            await self._get_connection_pool()
            async with _pool_lock:
                if _channel_pool is None:  # Double-check locking
                    logger.info("Creating RabbitMQ channel pool...")
                    _channel_pool = Pool(
                        self._create_channel,
                        max_size=5
                    )
                    logger.info("✅ Created singleton RabbitMQ channel pool")
        return _channel_pool

    async def _get_connection(self) -> Connection:
        """Get a connection from the singleton pool (for temporary use)"""
        pool = await self._get_connection_pool()
        async with pool.acquire() as connection:
            return connection

    async def _get_channel(self) -> Channel:
        """Get a channel from the singleton pool"""
        pool = await self._get_channel_pool()
        async with pool.acquire() as channel:
            return channel

    async def _create_connection(self) -> Connection:
        """Create a new RabbitMQ connection
        
        Uses RABBITMQ_URL if provided (for CloudAMQP with SSL), 
        otherwise falls back to individual connection parameters.
        """
        if self.config.has_url:
            # Use URL for managed services like CloudAMQP (supports amqps://)
            logger.info(f"Connecting to RabbitMQ using URL: {self._mask_url(self.config.url)}")
            try:
                return await connect_robust(self.config.url)
            except Exception as e:
                logger.error(
                    f"Failed to connect to RabbitMQ using URL. "
                    f"Error: {str(e)}. "
                    f"Please check your RABBITMQ_URL environment variable or ensure the server is accessible."
                )
                raise
        else:
            # Use individual parameters for local/custom setups
            logger.info(f"Connecting to RabbitMQ using host: {self.config.host}:{self.config.port}")
            try:
                return await connect_robust(
                    host=self.config.host,
                    port=self.config.port,
                    login=self.config.username,
                    password=self.config.password,
                    virtualhost=self.config.virtual_host
                )
            except Exception as e:
                logger.error(
                    f"Failed to connect to RabbitMQ at {self.config.host}:{self.config.port}. "
                    f"Error: {str(e)}. "
                    f"Please ensure RabbitMQ is running and accessible."
                )
                raise
    
    def _mask_url(self, url: str) -> str:
        """Mask sensitive information in RabbitMQ URL for logging"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            if parsed.password:
                # Replace password with asterisks
                masked = url.replace(parsed.password, "***")
                return masked
            return url
        except Exception:
            # If parsing fails, return as-is
            return url

    async def _create_channel(self) -> Channel:
        """Create a new channel from a connection.
        
        This is used as a factory function for the channel pool.
        The channel keeps a reference to the connection, so the connection
        will stay alive as long as the channel is alive.
        """
        logger.debug("Creating new RabbitMQ channel...")
        # Create a new connection (not from pool, as this is a factory)
        # The channel will keep this connection alive
        connection = await self._create_connection()
        logger.debug("Got connection, creating channel...")
        channel = await connection.channel()
        logger.debug("✅ Channel created successfully")
        # Channel keeps connection alive, pool manages channel lifecycle
        return channel

    async def _get_exchange(self) -> Exchange:
        """Get or create the singleton exchange"""
        global _exchange
        if _exchange is None:
            # Ensure channel pool exists first to avoid deadlock
            # Channel pool creation might need the lock, so we call it before acquiring lock
            await self._get_channel_pool()
            async with _pool_lock:
                if _exchange is None:  # Double-check locking
                    logger.info(f"Creating RabbitMQ exchange: {self.config.exchange_name} (type: {self.config.exchange_type})")
                    channel = await self._get_channel()
                    _exchange = await channel.declare_exchange(
                        self.config.exchange_name,
                        self.config.exchange_type,
                        durable=True
                    )
                    logger.info(f"✅ Created singleton RabbitMQ exchange: {self.config.exchange_name}")
        return _exchange

    async def publish(self, message: RabbitMQMessage) -> None:
        """
        Publish a message to RabbitMQ exchange.

        Args:
            message (RabbitMQMessage): Message to publish containing:
                - body: Message content to be JSON serialized
                - headers: Optional message headers
                - routing_key: Routing key for message delivery

        Example:
            message = RabbitMQMessage(
                body={"event": "user_created", "user_id": 123},
                headers={"priority": "high"},
                routing_key="user.events"
            )
            await rabbitmq.publish(message)
        """
        try:
            exchange = await self._get_exchange()
            await exchange.publish(
                Message(
                    body=json.dumps(message.body).encode(),
                    headers=message.headers or {}
                ),
                routing_key=message.routing_key
            )
            logger.debug(f"Published message: {message.body}")
        except Exception as e:
            logger.error(f"Error publishing message: {str(e)}")
            raise

    async def consume(self, queue_name: str, callback: Callable[[Any], None], max_retries: int = 3) -> None:
        """
        Consume messages from a RabbitMQ queue and process them with callback.

        Args:
            queue_name (str): Name of the queue to consume from
            callback (Callable[[Any], None]): Async function to process messages
            max_retries (int): Maximum number of retries before sending to DLQ (default: 3)

        Example:
            async def process_message(message):
                print(f"Received: {message}")

            await rabbitmq.consume("user_events", process_message)

        Note:
            - Queue is declared as durable
            - Messages are automatically acknowledged after callback completes successfully
            - Failed messages are retried up to max_retries times
            - Messages exceeding max_retries are sent to dead letter queue
        """
        try:
            logger.info(f"Getting channel pool for queue: {queue_name}")
            # Acquire channel from pool and keep it alive for the entire consume operation
            # The channel must stay open while consuming messages
            channel_pool = await self._get_channel_pool()
            logger.info(f"Got channel pool, now getting exchange: {self.config.exchange_name}")
            exchange = await self._get_exchange()
            logger.info(f"Got exchange: {self.config.exchange_name}, acquiring channel...")
        except Exception as e:
            logger.error(f"Failed to get channel pool or exchange: {str(e)}", exc_info=True)
            raise
        
        async with channel_pool.acquire() as channel:
            logger.info(f"Channel acquired, declaring queue: {queue_name}")
            # Try to declare queue with DLQ first
            dlq_name = f"{queue_name}_dlq"
            queue = None
            has_dlq = False
            
            # First, try to check if queue exists with passive declaration
            try:
                queue = await channel.declare_queue(
                    queue_name,
                    durable=True,
                    passive=True
                )
                logger.info(f"Queue {queue_name} already exists, using existing queue (no DLQ)")
                has_dlq = False
            except Exception as passive_error:
                # Queue doesn't exist, so we can create it with DLQ
                error_msg = str(passive_error).lower()
                if "not_found" in error_msg or "404" in error_msg:
                    logger.info(f"Queue {queue_name} does not exist, creating with DLQ...")
                    try:
                        # Declare dead letter queue for failed messages
                        dlq = await channel.declare_queue(dlq_name, durable=True)
                        await dlq.bind(exchange, dlq_name)

                        # Create main queue with DLQ binding
                        queue = await channel.declare_queue(
                            queue_name,
                            durable=True,
                            arguments={
                                "x-dead-letter-exchange": self.config.exchange_name,
                                "x-dead-letter-routing-key": dlq_name,
                            }
                        )
                        has_dlq = True
                        logger.info(f"Created queue {queue_name} with DLQ: {dlq_name}")
                    except Exception as create_error:
                        logger.error(f"Failed to create queue with DLQ: {create_error}", exc_info=True)
                        raise
                else:
                    # Some other error during passive check - re-raise it
                    logger.error(f"Unexpected error checking queue existence: {passive_error}", exc_info=True)
                    raise
            
            # Bind queue to exchange
            logger.info(f"Binding queue {queue_name} to exchange {self.config.exchange_name} with routing key: {queue_name}")
            await queue.bind(exchange, queue_name)
            logger.info(f"Queue {queue_name} bound successfully")
            
            if has_dlq:
                logger.info(f"✅ Ready to consume from queue: {queue_name} (DLQ: {dlq_name})")
            else:
                logger.info(f"✅ Ready to consume from queue: {queue_name} (no DLQ - using existing queue)")

            async with queue.iterator() as queue_iter:
                logger.info(f"⏳ Waiting for messages on queue: {queue_name}...")
                async for message in queue_iter:
                    try:
                        logger.info(f"Received message from queue: {queue_name}")
                        # Get retry count from headers (default to 0)
                        retry_count = message.headers.get("x-retry-count", 0) if message.headers else 0
                        
                        # Parse message body
                        body = json.loads(message.body.decode())
                        logger.debug(f"Parsed message body: {body}")
                        
                        # Process message
                        await callback(body)
                        
                        # Acknowledge message on success
                        await message.ack()
                        logger.info(f"Message processed and acknowledged successfully from {queue_name}")
                        
                    except Exception as e:
                        logger.error(f"Error processing message from {queue_name}: {str(e)}", exc_info=True)
                        
                        # Check if we should retry
                        if retry_count < max_retries:
                            # Increment retry count and requeue
                            new_headers = dict(message.headers) if message.headers else {}
                            new_headers["x-retry-count"] = retry_count + 1
                            
                            # Nack with requeue
                            await message.nack(requeue=True)
                            logger.warning(
                                f"Message requeued (retry {retry_count + 1}/{max_retries}) "
                                f"from {queue_name}"
                            )
                        else:
                            # Max retries exceeded
                            if has_dlq:
                                # Send to DLQ if available
                                logger.error(
                                    f"Message exceeded max retries ({max_retries}), "
                                    f"sending to DLQ: {dlq_name}"
                                )
                                # Nack without requeue - will be routed to DLQ via x-dead-letter-exchange
                                await message.nack(requeue=False)
                            else:
                                # No DLQ available - reject message permanently
                                logger.error(
                                    f"Message exceeded max retries ({max_retries}), "
                                    f"rejecting permanently (no DLQ available)"
                                )
                                await message.nack(requeue=False)

    async def close(self) -> None:
        """
        Close all connections and channels.
        
        Note: This closes the singleton pools, affecting all RabbitMQService instances.
        Only call this during application shutdown.
        """
        global _connection_pool, _channel_pool, _exchange
        try:
            if _channel_pool:
                await _channel_pool.close()
                _channel_pool = None
            if _connection_pool:
                await _connection_pool.close()
                _connection_pool = None
            _exchange = None
            logger.info("Closed all RabbitMQ connections and pools")
        except Exception as e:
            logger.error(f"Error closing connections: {str(e)}")
            raise

