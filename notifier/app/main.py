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
from app.consumers.welcome_match_consumer import WelcomeMatchConsumer
from shared.events import NOTIFICATION_INTENT, BACKGROUND_WELCOME_MATCH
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
    
    # Initialize consumers
    logger.info("🐰 Initializing Queue Consumers...")
    notification_consumer = NotificationConsumer()
    welcome_match_consumer = WelcomeMatchConsumer()
    rabbitmq = RabbitMQClient()
    
    # Start consuming
    notification_consume_task = asyncio.create_task(
        rabbitmq.consume(NOTIFICATION_INTENT, notification_consumer.process_message)
    )
    welcome_match_consume_task = asyncio.create_task(
        rabbitmq.consume(BACKGROUND_WELCOME_MATCH, welcome_match_consumer.process_message)
    )
    
    logger.info(f"✅ Consuming from: {NOTIFICATION_INTENT}")
    logger.info(f"✅ Consuming from: {BACKGROUND_WELCOME_MATCH}")
    
    logger.info("🚀 NOTIFIER SERVICE READY")
    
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
            
            # 2. Monitor consumer tasks
            if notification_consume_task.done():
                try:
                    notification_consume_task.result()
                    logger.error("❌ Notification consumer task finished unexpectedly")
                except Exception as e:
                    logger.critical(f"💥 Notification consumer task crashed: {e}", exc_info=True)
                sys.exit(1)

            if welcome_match_consume_task.done():
                try:
                    welcome_match_consume_task.result()
                    logger.error("❌ Welcome match consumer task finished unexpectedly")
                except Exception as e:
                    logger.critical(f"💥 Welcome match consumer task crashed: {e}", exc_info=True)
                sys.exit(1)
                
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    
    # Graceful shutdown
    logger.info("🛑 NOTIFIER SERVICE SHUTTING DOWN")
    
    # Cancel consumer tasks
    logger.info("🐰 Stopping Consumers...")
    notification_consume_task.cancel()
    welcome_match_consume_task.cancel()
    
    try:
        await asyncio.gather(notification_consume_task, welcome_match_consume_task, return_exceptions=True)
    except Exception:
        pass
    logger.info("✅ Consumers Stopped")
    
    # Close connections
    logger.info("🔌 Closing Connections...")
    await rabbitmq.close()
    await shutdown_db()
    
    logger.info("👋 NOTIFIER SERVICE SHUTDOWN COMPLETE")


if __name__ == "__main__":
    asyncio.run(main())
