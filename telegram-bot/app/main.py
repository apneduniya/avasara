import asyncio
import sys
import os
from pathlib import Path


pythonpath = os.environ.get("PYTHONPATH", "")
is_docker = "/shared" in pythonpath or any("/shared" in p for p in sys.path)

if not is_docker:
    # Local development: add workspace root to path
    workspace_root = Path(__file__).parent.parent.parent
    workspace_root_str = str(workspace_root)
    # Only add if it's a valid path, exists, contains shared/, and not already in sys.path
    shared_path = workspace_root / "shared"
    if workspace_root_str not in sys.path and shared_path.exists() and shared_path.is_dir():
        sys.path.insert(0, workspace_root_str)

from app.core.logging import logger
from app.provider.bot_controller import get_bot_controller
from app.utils.server_consumer import ServerConsumer

# Global references for cleanup
_bot_controller = None
_server_consumer = None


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


async def shutdown() -> None:
    """Gracefully shutdown all services"""
    logger.info("Shutting down gracefully...")
    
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
    
    Starts both the bot and the RabbitMQ consumer.
    The bot will start even if RabbitMQ is unavailable.
    Both services run concurrently and only shut down on KeyboardInterrupt.
    """
    bot_task = None
    consumer_task = None
    
    try:
        # Create tasks for bot and consumer
        bot_task = asyncio.create_task(start_bot())
        consumer_task = asyncio.create_task(start_server_consumer())
        
        # Run both tasks concurrently
        await asyncio.gather(bot_task, consumer_task, return_exceptions=True)
                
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