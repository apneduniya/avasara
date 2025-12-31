import asyncio

from app.services.core.rabbitmq import RabbitMQService
from app.services.notification.telegram import TelegramNotificationService
from app.services.server.user import UserService
from app.core.logging import logger
from app.core.config import config
from app.models.rabbitmq import OpportunityNotification


class ServerConsumer:
    """Consumer for processing server notifications from RabbitMQ"""
    
    def __init__(self):
        self.rabbitmq = RabbitMQService()
        self.queue_name = "opportunity_notifications"
        self.max_retries = 10  # Maximum number of connection retries
        self.retry_delay = 5  # Initial retry delay in seconds
        self.max_retry_delay = 300  # Maximum retry delay (5 minutes)
        self._should_stop = False
        self.user_service = UserService()
    
    async def _create_new_rabbitmq_service(self) -> None:
        """Create a new RabbitMQ service instance to avoid stale connections"""
        try:
            if self.rabbitmq:
                await self.rabbitmq.close()
        except Exception:
            pass  # Ignore errors when closing old connection
        self.rabbitmq = RabbitMQService()

    async def _process_message(self, message: dict) -> None:
        """Process a single notification message
        
        Args:
            message (dict): Message containing username, message, timestamp, and optional enriched data
        """
        try:
            logger.debug(f"Received message from queue: {message}")
            
            # Convert the message dictionary to an OpportunityNotification object
            data = OpportunityNotification(**message)

            username = data.username
            text = data.message

            logger.info(f"Processing notification for username: {username}")

            # Check user notification preferences before sending
            preferences = self.user_service.get_notification_preferences(username)
            if preferences:
                if preferences.get("notifications_paused", False):
                    logger.info(f"Notifications paused for {username}, skipping notification")
                    return
                
                # For daily/weekly frequencies, we would queue for batch sending
                # For now, we'll still send realtime but log the preference
                frequency = preferences.get("notification_frequency", "realtime")
                if frequency != "realtime":
                    logger.debug(f"User {username} has {frequency} frequency preference, but sending immediately (batch not implemented yet)")

            # Log enriched notification metadata if available
            if data.matched_skills or data.opportunity_type or data.location_match is not None:
                logger.info(
                    f"Processing enriched notification for {username} | "
                    f"Type: {data.opportunity_type} | "
                    f"Matched skills: {len(data.matched_skills) if data.matched_skills else 0} | "
                    f"Location match: {data.location_match}"
                )

            telegram_notification_service = TelegramNotificationService(username=username)
            await telegram_notification_service.initialize()
            
            await telegram_notification_service.send_notification(
                text,
                opportunity_id=data.opportunity_id
            )
            await telegram_notification_service.end()
            logger.info(f"Successfully sent enriched notification to username: {username}")
            
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}", exc_info=True)
            logger.error(f"Message that failed: {message}")
            raise

    async def _interruptible_sleep(self, duration: float) -> None:
        """Sleep that can be interrupted by checking _should_stop frequently"""
        check_interval = 1.0  # Check every second
        elapsed = 0.0
        
        while elapsed < duration and not self._should_stop:
            sleep_time = min(check_interval, duration - elapsed)
            await asyncio.sleep(sleep_time)
            elapsed += sleep_time

    async def start_consuming(self) -> None:
        """Start consuming messages from RabbitMQ with retry logic"""
        retry_count = 0
        current_delay = self.retry_delay
        
        logger.info(f"🚀 Starting Telegram notification consumer for queue: {self.queue_name}")
        
        while not self._should_stop and retry_count < self.max_retries:
            try:
                logger.info(f"Attempting to start consuming from queue: {self.queue_name} (attempt {retry_count + 1}/{self.max_retries})")
                await self.rabbitmq.consume(self.queue_name, self._process_message)
                # If we get here, consumption stopped normally
                logger.info("Consumer stopped normally")
                break
            except asyncio.CancelledError:
                logger.info("Consumer cancelled, shutting down...")
                raise
            except Exception as e:
                logger.error(f"Exception type: {type(e).__name__}", exc_info=True)
                if self._should_stop:
                    logger.info("Consumer shutdown requested, stopping retries...")
                    break
                    
                retry_count += 1
                error_msg = str(e)
                
                logger.error(
                    f"Error connecting to RabbitMQ (attempt {retry_count}/{self.max_retries}): {error_msg}\n"
                    f"Please check:\n"
                    f"1. RabbitMQ server is running and accessible\n"
                    f"2. RABBITMQ_URL or RABBITMQ_HOST/PORT environment variables are correct\n"
                    f"3. Network connectivity to RabbitMQ server\n"
                    f"4. Firewall rules allow connection to RabbitMQ port"
                )
                
                if retry_count >= self.max_retries:
                    logger.warning(
                        f"Max retries ({self.max_retries}) reached. "
                        f"Bot will continue running but notifications will not be processed. "
                        f"Consumer will retry in the background with {self.max_retry_delay}s intervals."
                    )
                    # Continue retrying indefinitely but with longer delays
                    current_delay = self.max_retry_delay
                else:
                    logger.info(f"Retrying connection in {current_delay} seconds...")
                    await self._interruptible_sleep(current_delay)
                    # Exponential backoff: double the delay, but cap at max_retry_delay
                    current_delay = min(current_delay * 2, self.max_retry_delay)
                
                if not self._should_stop:
                    # Create a new RabbitMQ service instance for the next retry
                    await self._create_new_rabbitmq_service()
        
        # If we exit the loop and haven't stopped, keep retrying with max delay
        while not self._should_stop:
            try:
                logger.info("Retrying RabbitMQ connection...")
                await self.rabbitmq.consume(self.queue_name, self._process_message)
                break
            except asyncio.CancelledError:
                logger.info("Consumer cancelled, shutting down...")
                raise
            except Exception as e:
                if self._should_stop:
                    logger.info("Consumer shutdown requested, stopping retries...")
                    break
                logger.warning(f"RabbitMQ connection failed, retrying in {self.max_retry_delay} seconds: {str(e)}")
                await self._interruptible_sleep(self.max_retry_delay)
                if not self._should_stop:
                    # Create a new RabbitMQ service instance for the next retry
                    await self._create_new_rabbitmq_service()

    async def close(self) -> None:
        """Close RabbitMQ connections"""
        self._should_stop = True
        try:
            await self.rabbitmq.close()
        except Exception as e:
            logger.warning(f"Error closing RabbitMQ connections: {str(e)}")


if __name__ == "__main__":
    async def main():
        consumer = ServerConsumer()
        try:
            await consumer.start_consuming()
        except KeyboardInterrupt:
            logger.info("Stopping consumer...")
        finally:
            await consumer.close()

    asyncio.run(main())