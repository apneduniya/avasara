# Setup shared module path before any other imports
from app.core import path_setup  # noqa: F401

import asyncio

from app.core.logging import logger
from app.provider.bot_controller import get_bot_controller
from app.utils.server_consumer import ServerConsumer

# Global references for cleanup
_bot_controller = None
_server_consumer = None


async def start_bot(shutdown_event: asyncio.Event) -> None:
    """Start the bot controller with automatic restart on stop.
    
    This function runs continuously, restarting polling when it stops.
    This allows TelegramNotificationService to temporarily stop polling
    for sending messages, and polling will automatically resume.
    """
    global _bot_controller
    _bot_controller = get_bot_controller()
    
    while not shutdown_event.is_set():
        try:
            await _bot_controller.start()
            # If start() returns, polling was stopped (e.g., by TelegramNotificationService)
            # Check if shutdown was requested before restarting
            if shutdown_event.is_set():
                logger.info("Shutdown requested, stopping bot...")
                break
            # Wait a bit before restarting to avoid rapid restart loops
            logger.info("Polling stopped, will restart in 1 second...")
            await asyncio.sleep(1)
        except asyncio.CancelledError:
            logger.info("Bot cancelled, shutting down...")
            raise
        except Exception as e:
            if shutdown_event.is_set():
                logger.info("Shutdown requested during error handling, stopping bot...")
                break
            logger.error(f"Bot error: {e}")
            # On error, wait before retrying to avoid rapid error loops
            await asyncio.sleep(5)


async def start_server_consumer() -> None:
    """Start the server consumer with error handling.
    
    This allows the bot to start even if RabbitMQ is unavailable.
    The consumer will retry in the background.
    """
    global _server_consumer
    _server_consumer = ServerConsumer()
    try:
        await _server_consumer.start_consuming()
    except asyncio.CancelledError:
        logger.info("Consumer cancelled, shutting down...")
        raise
    except Exception as e:
        logger.error(f"Server consumer failed: {e}")
        logger.info("Bot will continue running, but notifications may not be processed until RabbitMQ is available.")


async def shutdown() -> None:
    """Gracefully shutdown all services with proper error handling"""
    logger.info("🛑 Shutdown signal received, starting graceful shutdown...")
    
    import asyncio
    shutdown_timeout = 30  # 30 seconds timeout for shutdown
    
    try:
        # Wait for in-flight operations with timeout
        logger.info("⏳ Waiting for in-flight operations to complete...")
        await asyncio.wait_for(asyncio.sleep(2), timeout=5.0)  # Give operations 2 seconds to complete
    except asyncio.TimeoutError:
        logger.warning("⏰ Shutdown timeout reached, forcing shutdown...")
    
    # Close RabbitMQ consumer
    if _server_consumer:
        logger.info("🐰 Closing RabbitMQ consumer...")
        try:
            await _server_consumer.close()
            logger.info("✅ RabbitMQ consumer closed")
        except Exception as e:
            logger.warning(f"⚠️  Error closing consumer: {e}", exc_info=True)
    
    # Close RabbitMQ connections
    logger.info("🐰 Closing RabbitMQ connections...")
    try:
        from app.services.core.rabbitmq import RabbitMQService
        rabbitmq_service = RabbitMQService()
        await rabbitmq_service.close()
        logger.info("✅ RabbitMQ connections closed")
    except Exception as e:
        logger.warning(f"⚠️  Error closing RabbitMQ connections: {e}", exc_info=True)
    
    # Close bot controller
    if _bot_controller:
        logger.info("🤖 Closing bot controller...")
        try:
            await _bot_controller.close()
            logger.info("✅ Bot controller closed")
        except Exception as e:
            logger.warning(f"⚠️  Error closing bot: {e}", exc_info=True)
    
    logger.info("👋 Shutdown complete")


async def main() -> None:
    """Main entry point for the bot.
    
    Starts both the bot and the RabbitMQ consumer.
    The bot will start even if RabbitMQ is unavailable.
    Both services run concurrently and shut down gracefully on SIGTERM/SIGINT.
    """
    import signal
    
    bot_task = None
    consumer_task = None
    shutdown_event = asyncio.Event()
    
    def signal_handler(signum, frame):
        """Handle shutdown signals"""
        sig_name = signal.Signals(signum).name
        logger.info(f"Received {sig_name} signal, initiating shutdown...")
        shutdown_event.set()
    
    # Register signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        # Create tasks for bot and consumer
        bot_task = asyncio.create_task(start_bot(shutdown_event))
        consumer_task = asyncio.create_task(start_server_consumer())
        
        # Wait for shutdown signal or task completion
        done, pending = await asyncio.wait(
            [bot_task, consumer_task, asyncio.create_task(shutdown_event.wait())],
            return_when=asyncio.FIRST_COMPLETED
        )
        
        # Cancel remaining tasks
        for task in pending:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received...")
        # Cancel both tasks
        if bot_task and not bot_task.done():
            bot_task.cancel()
        if consumer_task and not consumer_task.done():
            consumer_task.cancel()
        
        # Wait for tasks to finish cancellation
        if bot_task:
            try:
                await asyncio.wait_for(bot_task, timeout=2.0)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass
        if consumer_task:
            try:
                await asyncio.wait_for(consumer_task, timeout=2.0)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass
    finally:
        # Ensure cleanup happens
        await shutdown()


if __name__ == "__main__":
    asyncio.run(main())