import asyncio
import logging
import signal
import sys

from consumers.rank_consumer import RankConsumer
from shared.events import RANK_OPPORTUNITY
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
    """Main entry point for ranker service"""
    logger.info("🚀 Ranker Service Starting")
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Check database connection
    db_ok = await check_database_connection()
    if not db_ok:
        logger.error("❌ Database unavailable, exiting")
        sys.exit(1)
    logger.info("✅ Database connected")
    
    # Initialize consumer
    logger.info("🐰 Starting Queue Consumer")
    consumer = RankConsumer()
    rabbitmq = RabbitMQClient()
    
    # Start consuming
    consume_task = asyncio.create_task(
        rabbitmq.consume(RANK_OPPORTUNITY, consumer.process_message)
    )
    logger.info(f"✅ Consuming from {RANK_OPPORTUNITY}")
    
    # Keep running until shutdown signal
    try:
        while not shutdown_flag:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    
    # Graceful shutdown
    logger.info("🛑 Shutting Down Ranker Service")
    
    # Cancel consumer task
    logger.info("🐰 Stopping Consumer")
    consume_task.cancel()
    try:
        await consume_task
    except asyncio.CancelledError:
        pass
    
    # Close connections
    logger.info("Closing connections")
    await rabbitmq.close()
    
    from infra.postgres import shutdown as shutdown_db
    await shutdown_db()
    
    logger.info("✅ Ranker Service Shutdown Complete")


if __name__ == "__main__":
    asyncio.run(main())
