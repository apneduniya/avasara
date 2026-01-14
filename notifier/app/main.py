"""
Notifier Service - Delivers notifications through various channels.

This is a standalone worker service that:
1. Consumes notification intents from RabbitMQ
2. Applies notification policies (rate limiting, budget)
3. Delivers notifications via Telegram, Email, etc.
"""

import asyncio
import logging
import signal
import sys

from app.consumers.notification_consumer import NotificationConsumer
from shared.events import NOTIFICATION_INTENT
from infra.postgres import check_database_connection, shutdown as shutdown_db
from infra.rabbitmq import RabbitMQClient
from infra.config import config
from infra.redis_client.client import set_service_heartbeat
from datetime import datetime, timezone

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
    """Main entry point for notifier service"""
    logger.info("🚀 NOTIFIER SERVICE STARTING")
    logger.info(f"   Environment: {config.ENVIRONMENT}")
    
    service_name = "notifier"
    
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
    
    # Initialize consumer
    logger.info("🐰 Initializing Queue Consumer...")
    consumer = NotificationConsumer()
    rabbitmq = RabbitMQClient()
    
    # Start consuming
    consume_task = asyncio.create_task(
        rabbitmq.consume(NOTIFICATION_INTENT, consumer.process_message)
    )
    logger.info(f"✅ Consuming from queue: {NOTIFICATION_INTENT}")
    
    logger.info("🚀 NOTIFIER SERVICE READY")
    
    # Supervisor loop
    heartbeat_interval = 30
    last_heartbeat = 0
    
    # Keep running until shutdown signal
    try:
        while not shutdown_flag:
            # 1. Update heartbeat
            current_time = asyncio.get_event_loop().time()
            if current_time - last_heartbeat > heartbeat_interval:
                await set_service_heartbeat(
                    service_name, 
                    datetime.now(timezone.utc).isoformat()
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
    logger.info("🛑 NOTIFIER SERVICE SHUTTING DOWN")
    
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
    
    logger.info("👋 NOTIFIER SERVICE SHUTDOWN COMPLETE")


if __name__ == "__main__":
    asyncio.run(main())
