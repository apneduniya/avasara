import asyncio
import logging
import signal
import sys

from consumers.scrape_consumer import ScrapeConsumer
from scheduler.manager import SchedulerManager
from scheduler.resource_hub_scheduler import ResourceHubScheduler
from platforms.superteam.superteam_bounty_listing import SuperteamBountyListingResourceHub
from platforms.luma.luma_calendar import LumaCalendarResourceHub
from platforms.karma.karma_grants import KarmaGrantsResourceHub
from shared.events import SCRAPE_RESOURCE_HUB
from infra.postgres import check_database_connection
from infra.rabbitmq import RabbitMQClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global flag for graceful shutdown
shutdown_flag = False


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global shutdown_flag
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    shutdown_flag = True


async def main():
    """Main entry point for scraper service"""
    logger.info("🚀 Scraper Service Starting")
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Check database connection
    db_ok = await check_database_connection()
    if not db_ok:
        logger.error("❌ Database unavailable, exiting")
        sys.exit(1)
    logger.info("✅ Database connected")
    
    # Initialize scheduler
    logger.info("⏰ Initializing Scheduler")
    scheduler_manager = SchedulerManager()
    resource_scheduler = ResourceHubScheduler()
    
    # Register resource hubs
    resource_scheduler.register_resource_hub(SuperteamBountyListingResourceHub)
    resource_scheduler.register_resource_hub(LumaCalendarResourceHub)
    resource_scheduler.register_resource_hub(KarmaGrantsResourceHub)
    
    scheduler_manager.register_scheduler(resource_scheduler)
    scheduler_manager.create_all_schedules()
    scheduler_manager.start_all()
    logger.info("✅ Scheduler started")
    
    # Initialize consumer
    logger.info("🐰 Starting Queue Consumer")
    consumer = ScrapeConsumer()
    rabbitmq = RabbitMQClient()
    
    # Start consuming in background
    consume_task = asyncio.create_task(
        rabbitmq.consume(SCRAPE_RESOURCE_HUB, consumer.process_message)
    )
    logger.info(f"✅ Consuming from {SCRAPE_RESOURCE_HUB}")
    
    # Keep running until shutdown signal
    try:
        while not shutdown_flag:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    
    # Graceful shutdown
    logger.info("🛑 Shutting Down Scraper Service")
    
    # Stop scheduler
    logger.info("⏹️ Stopping Scheduler")
    scheduler_manager.shutdown_all()
    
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
    
    logger.info("✅ Scraper Service Shutdown Complete")


if __name__ == "__main__":
    asyncio.run(main())
