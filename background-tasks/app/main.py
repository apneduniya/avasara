"""
Background Tasks Service - Main Entry Point

Consumes RabbitMQ queues for:
1. background.process_feedback - User interaction persistence
2. background.recompute_for_user - Personalized opportunity recomputation
"""

import asyncio
import logging
import signal
import sys
from typing import Optional

from app.consumers.feedback_consumer import FeedbackConsumer
from app.consumers.recompute_consumer import RecomputeConsumer
from shared.events import BACKGROUND_PROCESS_FEEDBACK, BACKGROUND_RECOMPUTE_FOR_USER
from infra.postgres import check_database_connection, shutdown as shutdown_db
from infra.rabbitmq import RabbitMQClient
from infra.config import config
from infra.redis_client.client import close_redis, set_service_heartbeat
from shared.constants.timestamp import to_iso, utc_now

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class GracefulShutdown:
    """Handles graceful shutdown on SIGINT/SIGTERM"""
    
    def __init__(self):
        self.shutdown_flag = False
        self.tasks: list[asyncio.Task] = []
        self.rabbitmq: Optional[RabbitMQClient] = None
    
    def signal_handler(self, signum, frame):
        logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.shutdown_flag = True
    
    def register_task(self, task: asyncio.Task):
        self.tasks.append(task)
    
    async def cleanup(self):
        """Cancel all tasks and close connections"""
        logger.info("🛑 Shutting down Background Tasks Service")
        
        # Cancel consumer tasks
        for task in self.tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Close RabbitMQ
        if self.rabbitmq:
            await self.rabbitmq.close()
        
        # Close database and Redis
        await shutdown_db()
        await close_redis()
        
        logger.info("✅ Background Tasks Service Shutdown Complete")


async def main():
    """Main entry point for background-tasks service"""
    logger.info("🚀 Background Tasks Service Starting")
    
    service_name = "background-tasks"
    shutdown = GracefulShutdown()
    
    # Register signal handlers
    signal.signal(signal.SIGINT, shutdown.signal_handler)
    signal.signal(signal.SIGTERM, shutdown.signal_handler)
    
    # Check database connection
    db_ok = await check_database_connection()
    if not db_ok:
        logger.error("❌ Database unavailable, exiting")
        sys.exit(1)
    logger.info("✅ Database connected")
    
    # Initialize consumers and RabbitMQ client
    feedback_consumer = FeedbackConsumer()
    recompute_consumer = RecomputeConsumer()
    rabbitmq = RabbitMQClient()
    shutdown.rabbitmq = rabbitmq
    
    logger.info("🐰 Starting Queue Consumers")
    
    # Start consumer tasks
    tasks = {
        asyncio.create_task(
            rabbitmq.consume(BACKGROUND_PROCESS_FEEDBACK, feedback_consumer.process_message)
        ): BACKGROUND_PROCESS_FEEDBACK,
        asyncio.create_task(
            rabbitmq.consume(BACKGROUND_RECOMPUTE_FOR_USER, recompute_consumer.process_message)
        ): BACKGROUND_RECOMPUTE_FOR_USER
    }
    
    for task in tasks:
        shutdown.register_task(task)
        logger.info(f"✅ Consuming from {tasks[task]}")
    
    logger.info("🎯 Background Tasks Service Ready")
    
    # Supervisor loop
    heartbeat_interval = config.SERVICE_HEARTBEAT_INTERVAL
    last_heartbeat = 0
    
    try:
        while not shutdown.shutdown_flag:
            # 1. Update heartbeat
            current_time = asyncio.get_event_loop().time()
            if current_time - last_heartbeat > heartbeat_interval:
                await set_service_heartbeat(
                    service_name, 
                    to_iso(utc_now())
                )
                last_heartbeat = current_time
            
            # 2. Monitor tasks
            if tasks:
                done, pending = await asyncio.wait(
                    tasks.keys(), 
                    timeout=1.0, 
                    return_when=asyncio.FIRST_COMPLETED
                )
                
                for task in done:
                    if not shutdown.shutdown_flag:
                        queue_name = tasks[task]
                        try:
                            # This will raise an exception if the task failed
                            task.result()
                            logger.error(f"❌ Consumer task for {queue_name} finished unexpectedly")
                        except Exception as e:
                            logger.critical(f"💥 Consumer task for {queue_name} crashed: {e}", exc_info=True)
                        
                        # In production, if any consumer dies, we fail the entire service
                        # so that Docker/Kubernetes restarts it
                        logger.critical("🛑 Critical task failure. Initiating shutdown.")
                        sys.exit(1)
            else:
                await asyncio.sleep(1)
                
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    finally:
        # Graceful shutdown
        await shutdown.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
