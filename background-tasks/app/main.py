import asyncio
import logging
import signal
import sys

from consumers.feedback_consumer import FeedbackConsumer
from consumers.recompute_consumer import RecomputeConsumer
from shared.events import BACKGROUND_PROCESS_FEEDBACK, BACKGROUND_RECOMPUTE_FOR_USER
from infra.postgres import check_database_connection
from infra.rabbitmq import RabbitMQClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

shutdown_flag = False


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global shutdown_flag
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    shutdown_flag = True


async def main():
    """Main entry point for background-tasks service"""
    logger.info("🚀 Background Tasks Service Starting")
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Check database connection
    db_ok = await check_database_connection()
    if not db_ok:
        logger.error("❌ Database unavailable, exiting")
        sys.exit(1)
    logger.info("✅ Database connected")
    
    # Initialize consumers
    logger.info("🐰 Starting Queue Consumers")
    feedback_consumer = FeedbackConsumer()
    recompute_consumer = RecomputeConsumer()
    rabbitmq = RabbitMQClient()
    
    # Start consuming from both queues
    feedback_task = asyncio.create_task(
        rabbitmq.consume(BACKGROUND_PROCESS_FEEDBACK, feedback_consumer.process_message)
    )
    logger.info(f"✅ Consuming from {BACKGROUND_PROCESS_FEEDBACK}")
    
    recompute_task = asyncio.create_task(
        rabbitmq.consume(BACKGROUND_RECOMPUTE_FOR_USER, recompute_consumer.process_message)
    )
    logger.info(f"✅ Consuming from {BACKGROUND_RECOMPUTE_FOR_USER}")
    
    # Keep running until shutdown signal
    try:
        while not shutdown_flag:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    
    # Graceful shutdown
    logger.info("🛑 Shutting Down Background Tasks Service")
    
    # Cancel consumer tasks
    logger.info("🐰 Stopping Consumers")
    feedback_task.cancel()
    recompute_task.cancel()
    try:
        await feedback_task
    except asyncio.CancelledError:
        pass
    try:
        await recompute_task
    except asyncio.CancelledError:
        pass
    
    # Close connections
    logger.info("Closing connections")
    await rabbitmq.close()
    
    from infra.postgres import shutdown as shutdown_db
    from infra.redis_adapter import close_redis
    await shutdown_db()
    await close_redis()
    
    logger.info("✅ Background Tasks Service Shutdown Complete")


if __name__ == "__main__":
    asyncio.run(main())
