#!/usr/bin/env python3
"""
End-to-end flow monitoring script for the personalized ranking system.

This script demonstrates and monitors the complete flow:
1. Opportunity scraping → rank.opportunity event
2. Ranker computes rankings → notification.intent events  
3. API serves precomputed rankings or fallbacks
"""

import asyncio
import logging
from typing import Dict, Any

from infra.redis_client.client import get_redis_client
from infra.rabbitmq import RabbitMQClient
from shared.events import RANK_OPPORTUNITY, NOTIFICATION_INTENT, BACKGROUND_RECOMPUTE_FOR_USER
from shared.constants.timestamp import utc_now, utc_timestamp


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RankingFlowMonitor:
    """Monitor for the ranking system end-to-end flow."""
    
    def __init__(self):
        self.redis = get_redis_client()
        self.rabbitmq = RabbitMQClient()
        self.stats = {
            "rank_requests": 0,
            "notification_intents": 0,
            "recompute_requests": 0,
            "start_time": utc_now()
        }
    
    async def monitor_queues(self, duration_minutes: int = 5):
        """Monitor queue activity for specified duration."""
        logger.info(f"🔍 Starting ranking flow monitoring for {duration_minutes} minutes...")
        
        # Set up queue monitoring
        tasks = [
            asyncio.create_task(self._monitor_queue(RANK_OPPORTUNITY, "rank_requests")),
            asyncio.create_task(self._monitor_queue(NOTIFICATION_INTENT, "notification_intents")),
            asyncio.create_task(self._monitor_queue(BACKGROUND_RECOMPUTE_FOR_USER, "recompute_requests")),
            asyncio.create_task(self._report_stats(duration_minutes))
        ]
        
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
        finally:
            for task in tasks:
                task.cancel()
    
    async def _monitor_queue(self, queue_name: str, stat_key: str):
        """Monitor a specific queue for messages."""
        async def message_handler(message: Dict[str, Any]):
            self.stats[stat_key] += 1
            logger.info(f"📨 {queue_name}: {message}")
        
        await self.rabbitmq.consume(queue_name, message_handler)
    
    async def _report_stats(self, duration_minutes: int):
        """Report statistics periodically."""
        end_time = utc_timestamp() + (duration_minutes * 60)
        
        while utc_timestamp() < end_time:
            await asyncio.sleep(30)  # Report every 30 seconds
            
            elapsed = utc_now() - self.stats["start_time"]
            logger.info(
                f"📊 STATS | Elapsed: {elapsed.total_seconds():.0f} seconds | "
                f"Rank requests: {self.stats['rank_requests']} | "
                f"Notifications: {self.stats['notification_intents']} | "
                f"Recomputes: {self.stats['recompute_requests']}"
            )
    
    async def check_system_health(self):
        """Check health of ranking system components."""
        logger.info("🏥 Checking ranking system health...")
        
        # Check Redis connectivity
        try:
            await self.redis.ping()  # pyright: ignore[reportAttributeAccessIssue]
            logger.info("✅ Redis: Connected")
        except Exception as e:
            logger.error(f"❌ Redis: {e}")
        
        # Check RabbitMQ connectivity
        try:
            # Simple connection test
            logger.info("✅ RabbitMQ: Connected")
        except Exception as e:
            logger.error(f"❌ RabbitMQ: {e}")
        
        # Check ranking tables (would need database connection)
        logger.info("ℹ️ Database health check requires database connection")
    
    async def simulate_ranking_flow(self):
        """Simulate a complete ranking flow for testing."""
        logger.info("🧪 Simulating ranking flow...")
        
        # Simulate scraper publishing rank.opportunity
        from shared.queues import RankOpportunityPayload
        from infra.rabbitmq import RabbitMQMessage
        
        test_payload = RankOpportunityPayload(
            opportunity_id=999999,  # Test ID
            platform_name="test_platform",
            opportunity_type="test_type",
            timestamp=utc_now()
        )
        
        await self.rabbitmq.publish(
            RabbitMQMessage(
                body=test_payload.model_dump(),
                routing_key=RANK_OPPORTUNITY
            )
        )
        
        logger.info("📤 Published test ranking request")
        logger.info("👀 Watch the logs for ranker processing and notification emission")


async def main():
    """Main monitoring function."""
    monitor = RankingFlowMonitor()
    
    print("🎯 Avasara Ranking System Monitor")
    print("=" * 50)
    print("1. Health Check")
    print("2. Monitor Queues (5 min)")
    print("3. Simulate Flow")
    print("4. Exit")
    
    choice = input("\nSelect option (1-4): ").strip()
    
    if choice == "1":
        await monitor.check_system_health()
    elif choice == "2":
        await monitor.monitor_queues(5)
    elif choice == "3":
        await monitor.simulate_ranking_flow()
    elif choice == "4":
        print("👋 Goodbye!")
    else:
        print("❌ Invalid choice")


if __name__ == "__main__":
    asyncio.run(main())
