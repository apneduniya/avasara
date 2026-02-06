"""
Ranker Service - Matches opportunities to users and computes relevance scores.

This is a standalone worker service that:
1. Consumes ranking requests from RabbitMQ
2. Matches opportunities to users based on skills
3. Computes relevance scores
4. Publishes notification intents for matched users
"""

import asyncio
import logging
import signal
import sys

from app.consumers.rank_consumer import RankConsumer
from infra.scheduler.manager import SchedulerManager
from app.scheduler.trending_scheduler import TrendingScheduler
from shared.events import RANK_OPPORTUNITY
from infra.postgres import check_database_connection, shutdown as shutdown_db
from infra.rabbitmq import RabbitMQClient
from infra.config import config
from infra.redis_client.client import set_service_heartbeat
from shared.constants.timestamp import to_iso, utc_now

from app.core.logging import setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Global flag for graceful shutdown
shutdown_flag = False


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global shutdown_flag
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    shutdown_flag = True


async def main():
    """Main entry point for ranker service"""
    logger.info("🚀 RANKER SERVICE STARTING")
    logger.info(f"   Environment: {config.ENVIRONMENT}")
    
    service_name = "ranker"
    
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
        logger.info("⏰ Initializing Trending Scheduler...")
        scheduler_manager = SchedulerManager()
        trending_scheduler = TrendingScheduler()
        
        scheduler_manager.register_scheduler(trending_scheduler)
        scheduler_manager.create_all_schedules()
        scheduler_manager.start_all()
        logger.info("✅ Trending Scheduler Started")
    else:
        logger.info("⏸️  Scheduler Disabled (APSCHEDULER_ENABLED=false)")
    
    # Initialize consumer
    logger.info("🐰 Initializing Queue Consumer...")
    consumer = RankConsumer()
    rabbitmq = RabbitMQClient()
    
    # Start consuming
    consume_task = asyncio.create_task(
        rabbitmq.consume(RANK_OPPORTUNITY, consumer.process_message)
    )
    logger.info(f"✅ Consuming from queue: {RANK_OPPORTUNITY}")
    
    logger.info("🚀 RANKER SERVICE READY")
    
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
    
    # Graceful shutdown
    logger.info("🛑 RANKER SERVICE SHUTTING DOWN")
    
    # Stop scheduler
    if scheduler_manager:
        logger.info("⏹️  Stopping Scheduler...")
        scheduler_manager.shutdown_all()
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
    
    logger.info("👋 RANKER SERVICE SHUTDOWN COMPLETE")


if __name__ == "__main__":
    asyncio.run(main())
