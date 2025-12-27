import asyncio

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
    """
    bot_task = None
    consumer_task = None
    
    try:
        # Create tasks for bot and consumer
        bot_task = asyncio.create_task(start_bot())
        consumer_task = asyncio.create_task(start_server_consumer())
        
        # Wait for either task to complete or be cancelled
        done, pending = await asyncio.wait(
            [bot_task, consumer_task],
            return_when=asyncio.FIRST_COMPLETED
        )
        
        # Cancel remaining tasks
        for task in pending:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Check results
        for task in done:
            try:
                result = await task
                if isinstance(result, Exception):
                    logger.error(f"Task error: {result}")
            except asyncio.CancelledError:
                logger.info("Task was cancelled")
            except Exception as e:
                logger.error(f"Task exception: {e}")
                
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received...")
    except Exception as e:
        logger.error(f"An error occurred: {e}")
    finally:
        # Ensure cleanup happens
        await shutdown()


if __name__ == "__main__":
    asyncio.run(main())