import asyncio

from infra.rabbitmq import RabbitMQClient
from app.services.notification.telegram import TelegramNotificationService
from app.services.server.user import UserService
from app.core.logging import logger
from shared.queues import OpportunityNotificationPayload
from shared.utils.opportunity_link import get_custom_opportunity_link


class ServerConsumer:
    """Consumer for processing server notifications from RabbitMQ"""
    
    def __init__(self):
        self.rabbitmq = RabbitMQClient()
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
        self.rabbitmq = RabbitMQClient()

    async def _process_message(self, message: dict) -> None:
        """Process a single notification message

        Args:
            message (dict): Message containing user_id, username (optional), message, and enriched data
        """
        try:
            logger.debug(f"Received message from queue: {message}")

            # Convert the message dictionary to an OpportunityNotificationPayload object
            data = OpportunityNotificationPayload(**message)

            # Handle backward compatibility: prioritize user_id, fall back to username
            user_id = data.user_id
            username = data.username

            if not user_id and username:
                # Old format or missing user_id: use username as user_id for backward compatibility
                user_id = username
                logger.debug(f"Using username '{username}' as user_id for backward compatibility")

            if not user_id:
                logger.error(f"Message missing both user_id and username: {message}")
                raise ValueError("Message must contain either user_id or username")

            text = data.message

            logger.info(f"Processing notification for user_id: {user_id} (username: {username})")

            # First check if user is connected (has chat_id) - this is faster than checking preferences
            if not self.user_service.check_user_connected(telegram_username=username, user_id=user_id):
                logger.warning(f"Skipping notification for {user_id}: User hasn't started the bot. Message will be discarded.")
                return

            # Check user notification preferences before sending
            # Since we already verified the user is connected, preferences lookup should work,
            # but we handle failures gracefully by proceeding with default preferences
            preferences = self.user_service.get_notification_preferences(telegram_username=username, user_id=user_id)
            if preferences:
                if preferences.get("notifications_paused", False):
                    logger.info(f"Notifications paused for {user_id}, skipping notification")
                    return

                # For daily/weekly frequencies, we would queue for batch sending
                # For now, we'll still send realtime but log the preference
                frequency = preferences.get("notification_frequency", "realtime")
                if frequency != "realtime":
                    logger.debug(f"User {user_id} has {frequency} frequency preference, but sending immediately (batch not implemented yet)")
            else:
                # If preferences lookup failed for a connected user, log it but continue with defaults
                logger.debug(f"Could not retrieve preferences for connected user {user_id}, proceeding with defaults")

            # Log enriched notification metadata if available
            if data.matched_skills or data.opportunity_type or data.location_match is not None:
                logger.info(
                    f"Processing enriched notification for {user_id} | "
                    f"Type: {data.opportunity_type} | "
                    f"Matched skills: {len(data.matched_skills) if data.matched_skills else 0} | "
                    f"Location match: {data.location_match}"
                )

            telegram_notification_service = TelegramNotificationService(username=username, user_id=user_id)
            await telegram_notification_service.initialize()
            
            await telegram_notification_service.send_notification(
                text,
                opportunity_id=data.opportunity_id,
                application_url=get_custom_opportunity_link(opportunity_id=data.opportunity_id)
            )
            await telegram_notification_service.end()
            logger.info(f"✅ Successfully sent notification to {user_id} (opportunity: {data.opportunity_id})")
            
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
        """Start consuming messages from RabbitMQ with unified retry logic"""
        retry_count = 0
        current_delay = self.retry_delay
        
        logger.info(f"🚀 Starting Telegram notification consumer for queue: {self.queue_name}")
        
        while not self._should_stop:
            try:
                if retry_count > 0:
                    logger.info(f"Attempting to reconnect to RabbitMQ (attempt {retry_count + 1})")
                else:
                    logger.info(f"🔌 Connecting to RabbitMQ queue: {self.queue_name}")
                
                # This will log "Started consuming from {queue_name}" when successful
                await self.rabbitmq.consume(self.queue_name, self._process_message)
                
                # If we get here, consumption stopped normally
                logger.info("🛑 RabbitMQ consumer stopped normally")
                break
                
            except asyncio.CancelledError:
                logger.info("Consumer cancelled, shutting down...")
                raise
                
            except Exception as e:
                if self._should_stop:
                    logger.info("Consumer shutdown requested, stopping retries...")
                    break
                
                retry_count += 1
                error_msg = str(e)
                
                # Log helpful debugging info on first few failures
                if retry_count <= 3:
                    logger.error(
                        f"Error connecting to RabbitMQ (attempt {retry_count}): {error_msg}\n"
                        f"Please check:\n"
                        f"1. RabbitMQ server is running and accessible\n"
                        f"2. RABBITMQ_URL or RABBITMQ_HOST/PORT environment variables are correct\n"
                        f"3. Network connectivity to RabbitMQ server"
                    )
                else:
                    logger.warning(f"RabbitMQ connection failed (attempt {retry_count}): {error_msg}")
                
                # Use exponential backoff with max delay cap
                if retry_count >= self.max_retries:
                    current_delay = self.max_retry_delay
                    if retry_count == self.max_retries:
                        logger.warning(
                            f"Max retries ({self.max_retries}) reached. "
                            f"Continuing with {self.max_retry_delay}s intervals."
                        )
                
                logger.info(f"Retrying in {current_delay} seconds...")
                await self._interruptible_sleep(current_delay)
                
                # Exponential backoff up to max
                current_delay = min(current_delay * 2, self.max_retry_delay)
                
                if not self._should_stop:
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