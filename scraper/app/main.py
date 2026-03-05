"""
Scraper Service - Fetches opportunities from external platforms.

This is a standalone worker service that:
1. Runs scheduled scraping jobs
2. Consumes scrape requests from RabbitMQ
3. Publishes new opportunities to the ranking queue
"""

import asyncio
import signal
import sys


from app.consumers.scrape_consumer import ScrapeConsumer

from app.scheduler.resource_hub_scheduler import ResourceHubScheduler
from app.platforms.superteam import SuperteamBountyListingResourceHub, SuperteamProjectsListingResourceHub
from app.platforms.luma import LumaCalendarResourceHub
from app.platforms.luma.luma_nearby import LumaNearbyResourceHub
from app.platforms.karma import KarmaGrantsResourceHub
from app.platforms.peerlist import PeerlistJobsResourceHub
from app.platforms.firstdollar import FirstDollarBountiesResourceHub, FirstDollarJobsResourceHub

from core.resource_hub import ResourceHub
from infra.scheduler.manager import SchedulerManager

from shared.events import SCRAPE_RESOURCE_HUB
from infra.postgres import check_database_connection, shutdown as shutdown_db
from infra.rabbitmq import RabbitMQClient
from infra.config import config
from infra.redis_client.client import set_service_heartbeat
from shared.constants.timestamp import to_iso, utc_now

from app.core.logging import logger
from app.core.logging import setup_logging

# Setup logging
setup_logging()

# Global flag for graceful shutdown
shutdown_flag = False

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global shutdown_flag
    shutdown_flag = True


RESOURCE_HUBS_REGISTRY: dict[str, ResourceHub] = {
    "superteam_bounty_listing": SuperteamBountyListingResourceHub(),
    "superteam_projects_listing": SuperteamProjectsListingResourceHub(),

    "luma_calendar": LumaCalendarResourceHub(),
    "luma_nearby": LumaNearbyResourceHub(),

    # "karma_grants": KarmaGrantsResourceHub(),
    "peerlist_jobs": PeerlistJobsResourceHub(),
    
    "firstdollar_bounties": FirstDollarBountiesResourceHub(),
    "firstdollar_jobs": FirstDollarJobsResourceHub(), 
}


async def main():
    """Main entry point for scraper service"""
    global shutdown_flag

    logger.info("🚀 SCRAPER SERVICE STARTING")
    logger.info(f"   Environment: {config.ENVIRONMENT}")

    service_name = "scraper"
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Check database connection
    logger.info("🔌 Checking Database Connection...")
    db_ok = await check_database_connection()
    if not db_ok:
        logger.error("❌ Database unavailable, exiting")
        sys.exit(1)
    logger.info("✅ Database Connected")
    
    # Initialize scheduler
    scheduler_manager = None
    if config.APSCHEDULER_ENABLED:
        logger.info("⏰ Initializing Scheduler...")
        scheduler_manager = SchedulerManager()
        resource_scheduler = ResourceHubScheduler()
        
        # Register resource hubs for the scheduler
        for platform_name, resource_hub in RESOURCE_HUBS_REGISTRY.items():
            resource_scheduler.register_resource_hub(platform_name, resource_hub)
        
        scheduler_manager.register_scheduler(resource_scheduler)
        scheduler_manager.create_all_schedules()
        scheduler_manager.start_all()
        logger.info("✅ Scheduler Started")
    else:
        logger.info("⏸️  Scheduler Disabled (APSCHEDULER_ENABLED=false)")
    
    # Initialize consumer
    logger.info("🐰 Initializing Queue Consumer...")
    consumer = ScrapeConsumer()
    rabbitmq = RabbitMQClient()

    # Register resource hubs for the consumer
    for platform_name, resource_hub in RESOURCE_HUBS_REGISTRY.items():
        consumer.register_resource_hub(platform_name, resource_hub)
    
    # Start consuming in background
    consume_task = asyncio.create_task(
        rabbitmq.consume(SCRAPE_RESOURCE_HUB, consumer.process_message)
    )
    logger.info(f"✅ Consuming from queue: {SCRAPE_RESOURCE_HUB}")
    
    logger.info("🚀 SCRAPER SERVICE READY")
    
    # Supervisor loop
    heartbeat_interval = config.SERVICE_HEARTBEAT_INTERVAL
    last_heartbeat = 0
    
    # Keep running until shutdown signal
    try:
        while not shutdown_flag:
            # 1. Update heartbeat
            current_time = asyncio.get_event_loop().time()
            if current_time - last_heartbeat > heartbeat_interval:
                await set_service_heartbeat(
                    service_name, 
                    to_iso(utc_now())
                )
                last_heartbeat = current_time
            
            # 2. Monitor consumer task
            if consume_task.done():
                try:
                    # This will raise an exception if the task failed
                    consume_task.result()
                    logger.error("❌ Consumer task finished unexpectedly")
                except Exception as e:
                    logger.critical(f"💥 Consumer task crashed: {e}", exc_info=True)
                
                logger.critical("🛑 Critical task failure. Initiating shutdown.")
                sys.exit(1)
                
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    finally:
        # Always shutdown gracefully, even on KeyboardInterrupt
        pass
    
    # Graceful shutdown
    logger.info("🛑 SCRAPER SERVICE SHUTTING DOWN")

    # Set shutdown flag to stop any running operations
    shutdown_flag = True
    
    # Stop scheduler (don't wait for running jobs on Ctrl+C)
    if scheduler_manager:
        logger.info("⏹️  Stopping Scheduler...")
        try:
            scheduler_manager.shutdown_all(wait=False)  # Don't wait for long-running LLM jobs
        except Exception as e:
            logger.warning(f"Error shutting down scheduler: {e}")
        logger.info("✅ Scheduler Stopped")
    
    # Cancel consumer task
    logger.info("🐰 Stopping Consumer...")
    consume_task.cancel()
    try:
        await consume_task
    except asyncio.CancelledError:
        pass
    logger.info("✅ Consumer Stopped")
    
    # Close connections
    logger.info("🔌 Closing Connections...")
    await rabbitmq.close()
    await shutdown_db()
    
    logger.info("👋 SCRAPER SERVICE SHUTDOWN COMPLETE")


if __name__ == "__main__":
    asyncio.run(main())
