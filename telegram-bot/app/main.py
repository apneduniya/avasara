import asyncio
import sys
from pathlib import Path

# Add workspace root to Python path to allow importing from shared/
workspace_root = Path(__file__).parent.parent.parent
if str(workspace_root) not in sys.path:
    sys.path.insert(0, str(workspace_root))

from app.core.logging import logger
from app.provider.bot_controller import get_bot_controller
from app.utils.server_consumer import ServerConsumer
from app.utils.http_server import HTTPServer

# Global references for cleanup
_bot_controller = None
_server_consumer = None
_http_server = None


async def start_bot() -> None:
    """Start the bot controller"""
    global _bot_controller
    _bot_controller = get_bot_controller()
    try:
        await _bot_controller.start()
    except asyncio.CancelledError:
        logger.info("Bot cancelled, shutting down...")
        raise
    except Exception as e:
        logger.error(f"Bot error: {e}")
        raise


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


async def start_http_server() -> None:
    """Start the HTTP server for health checks and keep-alive endpoints"""
    global _http_server
    _http_server = HTTPServer()
    try:
        await _http_server.start()
        # Keep the server running indefinitely
        # The server will handle requests automatically, we just need to keep this task alive
        while True:
            await asyncio.sleep(1)  # Small sleep to allow cancellation checks
    except asyncio.CancelledError:
        logger.info("HTTP server cancelled, shutting down...")
        raise
    except Exception as e:
        logger.error(f"HTTP server error: {e}")
        raise


async def shutdown() -> None:
    """Gracefully shutdown all services"""
    logger.info("Shutting down gracefully...")
    
    # Close HTTP server
    if _http_server:
        try:
            await _http_server.close()
        except Exception as e:
            logger.warning(f"Error closing HTTP server: {e}")
    
    # Close consumer
    if _server_consumer:
        try:
            await _server_consumer.close()
        except Exception as e:
            logger.warning(f"Error closing consumer: {e}")
    
    # Close bot
    if _bot_controller:
        try:
            await _bot_controller.close()
        except Exception as e:
            logger.warning(f"Error closing bot: {e}")
    
    logger.info("Shutdown complete")


async def main() -> None:
    """Main entry point for the bot.
    
    Starts the bot, RabbitMQ consumer, and HTTP server.
    The bot will start even if RabbitMQ is unavailable.
    All services run concurrently and only shut down on KeyboardInterrupt.
    """
    bot_task = None
    consumer_task = None
    http_server_task = None
    
    try:
        # Create tasks for bot, consumer, and HTTP server
        bot_task = asyncio.create_task(start_bot())
        consumer_task = asyncio.create_task(start_server_consumer())
        http_server_task = asyncio.create_task(start_http_server())
        
        # Run all tasks concurrently
        await asyncio.gather(bot_task, consumer_task, http_server_task, return_exceptions=True)
                
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received...")
        # Cancel all tasks
        if bot_task and not bot_task.done():
            bot_task.cancel()
        if consumer_task and not consumer_task.done():
            consumer_task.cancel()
        if http_server_task and not http_server_task.done():
            http_server_task.cancel()
        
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
        if http_server_task:
            try:
                await asyncio.wait_for(http_server_task, timeout=2.0)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass
    finally:
        # Ensure cleanup happens
        await shutdown()


if __name__ == "__main__":
    asyncio.run(main())