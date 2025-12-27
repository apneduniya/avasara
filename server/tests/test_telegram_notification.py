"""
Test script to send a live opportunity notification via Telegram.

This script:
1. Fetches a real opportunity from the database
2. Publishes it to RabbitMQ
3. The Telegram bot consumes it and sends to your Telegram
"""
import asyncio
import sys
from datetime import datetime

# Add app to path
sys.path.insert(0, '/Users/thatsmeadarsh/myprograms/avasara/server')

from app.core.logging import logger
from app.service.core.rabbitmq import RabbitMQService
from app.schemas.rabbitmq import RabbitMQMessage
from app.repository.users_profile import UsersProfileRepository
from app.repository.opportunity import OpportunityRepository


async def test_telegram_notification(telegram_username_input: str):
    """Test sending a real opportunity notification to Telegram"""
    
    print("\n" + "="*60)
    print("🧪 TELEGRAM NOTIFICATION TEST")
    print("="*60 + "\n")
    
    # Step 1: Get your user profile by Telegram username
    print(f"📝 Step 1: Fetching user profile for @{telegram_username_input}...")
    users_repo = UsersProfileRepository()
    
    telegram_user = await users_repo.get_by_telegram_username(telegram_username_input)
    
    if not telegram_user:
        print(f"   ❌ No user found with Telegram username: @{telegram_username_input}")
        print("   💡 Tip: Make sure you've set your Telegram username in your profile")
        return
    
    if not telegram_user.opportunity_delivery_channel:
        print("   ❌ User doesn't have Telegram enabled!")
        return
    
    channel = telegram_user.opportunity_delivery_channel
    if not isinstance(channel, dict) or not channel.get("is_telegram"):
        print("   ❌ Telegram is not enabled for this user!")
        return
    
    telegram_username = channel.get("telegram_username")
    chat_id = channel.get("telegram_chat_id")
    
    print(f"   ✅ Found user: {telegram_user.full_name}")
    print(f"   📱 Telegram: @{telegram_username}")
    print(f"   💬 Chat ID: {chat_id or 'Not connected yet'}")
    
    if not chat_id:
        print(f"\n   ⚠️  Warning: No chat_id found for @{telegram_username}")
        print(f"   🔗 You need to start the bot first: https://t.me/avasara_bot?start=connect_telegram")
        print("\n   Press Enter after you've started the bot...")
        input()
    
    # Step 2: Get a real opportunity
    print("\n📦 Step 2: Fetching a live opportunity from database...")
    opp_repo = OpportunityRepository()
    opportunities = await opp_repo.get_paged_items_with_deadline(
        pageable={'page': 1, 'size': 5},
        params={}
    )
    
    if not opportunities or len(opportunities[0]) == 0:
        print("   ❌ No opportunities found in database!")
        return
    
    opportunity = opportunities[0][0]  # Get first opportunity
    print(f"   ✅ Found opportunity: {opportunity.title[:50]}...")
    print(f"   💰 Reward: {opportunity.reward_amount} {opportunity.reward_currency}")
    print(f"   🏢 Platform: {opportunity.platform_name}")
    print(f"   🔗 Link: {opportunity.platform_link[:60]}...")
    
    # Step 3: Create notification message
    print("\n✉️  Step 3: Creating notification message...")
    
    message_text = f"""
🎯 *New Opportunity Match!*

*{opportunity.title}*

💰 *Reward:* {opportunity.reward_amount} {opportunity.reward_currency}
🏢 *Platform:* {opportunity.platform_name}
📍 *Location:* {opportunity.location or 'Remote'}

*Description:*
{opportunity.description[:200]}...

🔗 [View Opportunity]({opportunity.platform_link})

_Matched based on your skills and preferences_
"""
    
    print(f"   ✅ Message created ({len(message_text)} characters)")
    
    # Step 4: Publish to RabbitMQ
    print("\n🐰 Step 4: Publishing to RabbitMQ...")
    
    try:
        rabbitmq = RabbitMQService()
        
        notification_data = {
            "username": telegram_username,
            "message": message_text,
            "timestamp": datetime.utcnow().isoformat(),
            "opportunity_id": opportunity.id,
            "opportunity_type": opportunity.opportunity_type,
        }
        
        message = RabbitMQMessage(
            body=notification_data,
            routing_key="opportunity_notifications"
        )
        
        await rabbitmq.publish(message)
        print("   ✅ Message published to queue: opportunity_notifications")
        
        await rabbitmq.close()
        
    except Exception as e:
        print(f"   ❌ Failed to publish message: {e}")
        logger.error(f"RabbitMQ publish error: {e}", exc_info=True)
        return
    
    # Step 5: Wait for delivery
    print("\n⏳ Step 5: Waiting for Telegram bot to deliver...")
    print(f"   📱 Check your Telegram chat with @avasara_bot")
    print(f"   ⏱️  This should arrive in a few seconds...")
    
    print("\n" + "="*60)
    print("✅ TEST COMPLETE!")
    print("="*60)
    print("\n💡 If you didn't receive the message:")
    print("   1. Make sure the Telegram bot is running")
    print("   2. Check you've started the bot: /start connect_telegram")
    print("   3. Check RabbitMQ logs for any errors")
    print("\n")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("\n❌ Usage: python test_telegram_notification.py <your_telegram_username>")
        print("   Example: python test_telegram_notification.py thatsmeadarsh")
        print("\n")
        sys.exit(1)
    
    telegram_username = sys.argv[1].lstrip('@')  # Remove @ if provided
    asyncio.run(test_telegram_notification(telegram_username))

