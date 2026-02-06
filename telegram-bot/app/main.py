# Setup shared module path before any other imports
from app.core import path_setup  # noqa: F401

import asyncio

from app.core.logging import logger, setup_logging
from app.provider.bot_controller import get_bot_controller
from app.utils.server_consumer import ServerConsumer
from infra.config import config

# Setup logging
setup_logging()

# Global references for cleanup
_bot_controller = None
_server_consumer = None


async def start_server_consumer() -> None:
    """Start the server consumer with error handling.
    
    This allows the bot to start even if RabbitMQ is unavailable.
    """
    global _server_consumer
    _server_consumer = ServerConsumer()
    
    try:
        logger.info("🐰 Starting RabbitMQ notification consumer...")
        await _server_consumer.start_consuming()
    except Exception as e:
        logger.error(f"❌ RabbitMQ consumer error: {e}")
        logger.info("⚠️ Bot will continue running, but notifications may not be processed until RabbitMQ is available.")


async def shutdown() -> None:
    """Graceful shutdown of all services."""
    logger.info("🛑 Initiating graceful shutdown...")
    
    # Close RabbitMQ consumer
    if _server_consumer:
        logger.info("🐰 Stopping RabbitMQ consumer...")
        try:
            await _server_consumer.close()
            logger.info("✅ RabbitMQ consumer closed")
        except Exception as e:
            logger.warning(f"⚠️ Error stopping consumer: {e}", exc_info=True)
    # Close RabbitMQ connections
    logger.info("🔌 Closing RabbitMQ connections...")
    try:
        from infra.rabbitmq import RabbitMQClient
        rabbitmq_client = RabbitMQClient()
        await rabbitmq_client.close()
        logger.info("✅ RabbitMQ connections closed")
    except Exception as e:
        logger.warning(f"⚠️ Error closing RabbitMQ connections: {e}", exc_info=True)
    
    # Close bot controller
    if _bot_controller:
        logger.info("🤖 Stopping bot controller...")
        try:
            await _bot_controller.close()
            logger.info("✅ Bot controller stopped")
        except Exception as e:
            logger.warning(f"⚠️ Error stopping bot: {e}", exc_info=True)
    
    logger.info("👋 Telegram Bot Service shutdown complete")


async def main() -> None:
    """Main entry point for the telegram-bot service."""
    global _bot_controller
    
    logger.info("🤖 Starting Telegram Bot Service...")
    logger.info(f"📊 Environment: {config.ENVIRONMENT}")
    logger.info(f"📝 Log Level: {config.LOG_LEVEL}")
    
    # Start RabbitMQ consumer in background
    consumer_task = asyncio.create_task(start_server_consumer())
    
    try:
        # Initialize bot controller
        _bot_controller = get_bot_controller()
        logger.info("🚀 Bot controller initialized")
        logger.info("📡 Starting Telegram polling...")
        logger.info("🎯 Bot is ready to receive messages and send notifications!")
        
        # Start polling - aiogram handles signals internally
        await _bot_controller._dispatcher.start_polling(_bot_controller._bot)
        
    except KeyboardInterrupt:
        logger.info("⚠️ Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"💥 Unexpected error: {e}", exc_info=True)
    finally:
        # Cancel consumer task
        if not consumer_task.done():
            consumer_task.cancel()
            try:
                await consumer_task
            except asyncio.CancelledError:
                pass
        
        # Cleanup
        await shutdown()


if __name__ == "__main__":
    asyncio.run(main())
