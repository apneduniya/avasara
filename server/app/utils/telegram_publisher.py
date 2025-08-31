import asyncio

from app.service.core.rabbitmq import RabbitMQService, RabbitMQMessage
from app.core.logging import logger
from app.schemas.rabbitmq import OpportunityNotification


class TelegramPublisher:
    """Publisher for sending Telegram notifications via RabbitMQ"""
    
    def __init__(self):
        self.rabbitmq = RabbitMQService()
        self.queue_name = "opportunity_notifications"
        logger.debug("Initialized TelegramPublisher")

    async def send_notification(self, username: str, message: str) -> None:
        """Send a notification to Telegram via RabbitMQ
        
        Args:
            username (str): Telegram username to send the message to
            message (str): The message content to send
        """
        logger.debug(f"TelegramPublisher: Preparing to send notification to username: {username}")
        logger.debug(f"Message preview: {message[:100]}{'...' if len(message) > 100 else ''}")
        
        if not username or not username.strip():
            logger.warning("TelegramPublisher: Empty username provided")
            raise ValueError("Username cannot be empty")
            
        if not message or not message.strip():
            logger.warning("TelegramPublisher: Empty message provided")
            raise ValueError("Message cannot be empty")
        
        try:
            data = OpportunityNotification(
                username=username,
                message=message
            )
            notification = RabbitMQMessage(
                body=data.model_dump(),
                routing_key=self.queue_name,
                headers={
                    "type": "telegram_notification",
                    "priority": "high"
                }
            )
            
            await self.rabbitmq.publish(notification)
            logger.info(f"TelegramPublisher: Successfully published notification for username: {username}")
            
        except Exception as e:
            logger.error(f"TelegramPublisher: Error publishing notification for {username}: {str(e)}", exc_info=True)
            raise

    async def close(self) -> None:
        """Close RabbitMQ connections"""
        logger.debug("TelegramPublisher: Closing RabbitMQ connections")
        try:
            await self.rabbitmq.close()
            logger.debug("TelegramPublisher: Successfully closed RabbitMQ connections")
        except Exception as e:
            logger.error(f"TelegramPublisher: Error closing RabbitMQ connections: {e}", exc_info=True)
            raise


# Example usage
async def main():
    publisher = TelegramPublisher()
    try:
        await publisher.send_notification(
            chat_id="123456789",
            message="<b>Hello!</b> This is a test notification.",
            parse_mode="HTML"
        )
    finally:
        await publisher.close()

if __name__ == "__main__":
    asyncio.run(main()) 