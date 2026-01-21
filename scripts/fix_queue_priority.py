#!/usr/bin/env python3
"""
Fix RabbitMQ queue priority configuration.

This script deletes all existing queues so they can be recreated with proper priority settings.
Run this when you get PRECONDITION_FAILED errors about x-max-priority.
"""

import asyncio
import os
import aio_pika


# Queue names (copied from shared/events/__init__.py)
ALL_QUEUES = [
    "scrape.resource_hub",
    "rank.opportunity", 
    "notification.intent",
    "opportunity_notifications",
    "background.process_feedback",
    "background.recompute_for_user",
]

ALL_DLQ_QUEUES = [
    "scrape.resource_hub_dlq",
    "rank.opportunity_dlq",
    "notification.intent_dlq", 
    "opportunity_notifications_dlq",
    "background.process_feedback_dlq",
    "background.recompute_for_user_dlq",
]


async def delete_all_queues():
    """Delete all queues to fix priority configuration issues."""
    
    # Try different environment variable names
    rabbitmq_url = (
        os.getenv("RABBITMQ_URL") or 
        os.getenv("CLOUDAMQP_URL") or
        "amqp://guest:guest@localhost:5672/"
    )
    
    try:
        print("🔧 Fixing RabbitMQ queue priority configuration...")
        print(f"🔗 Connecting to: {rabbitmq_url.replace('://', '://***:***@') if '@' in rabbitmq_url else rabbitmq_url}")
        
        # Connect to RabbitMQ
        connection = await aio_pika.connect_robust(rabbitmq_url)
        channel = await connection.channel()
        
        # Delete all main queues
        for queue_name in ALL_QUEUES:
            try:
                await channel.queue_delete(queue_name)
                print(f"✅ Deleted queue: {queue_name}")
            except Exception as e:
                print(f"⚠️  Queue {queue_name}: {e}")
        
        # Delete all DLQ queues  
        for dlq_name in ALL_DLQ_QUEUES:
            try:
                await channel.queue_delete(dlq_name)
                print(f"✅ Deleted DLQ: {dlq_name}")
            except Exception as e:
                print(f"⚠️  DLQ {dlq_name}: {e}")
        
        await connection.close()
        print("\n🚀 All queues deleted! They will be recreated with proper priority settings when services start.")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\n💡 Manual fix:")
        print("   1. Access RabbitMQ Management UI")
        print("   2. Go to Queues tab")
        print("   3. Delete these queues:")
        for queue in ALL_QUEUES + ALL_DLQ_QUEUES:
            print(f"      - {queue}")
        print("   4. Restart your services to recreate queues with priority support")
        return False
    
    return True


if __name__ == "__main__":
    success = asyncio.run(delete_all_queues())
    exit(0 if success else 1)
