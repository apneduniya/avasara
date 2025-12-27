"""
Simple test to send a Telegram notification directly via RabbitMQ.

Just provide your Telegram username and it will send a test message.
"""
import asyncio
import sys
from datetime import datetime

sys.path.insert(0, '/Users/thatsmeadarsh/myprograms/avasara/server')

from app.service.core.rabbitmq import RabbitMQService
from app.schemas.rabbitmq import RabbitMQMessage


async def send_test_notification(telegram_username: str):
    """Send a test notification to Telegram via RabbitMQ"""
    
    print("\n" + "="*60)
    print("🧪 TELEGRAM NOTIFICATION TEST (Simple)")
    print("="*60 + "\n")
    
    print(f"📱 Target: @{telegram_username}")
    print(f"⚠️  IMPORTANT: Make sure you've started the bot first:")
    print(f"   https://t.me/avasara_bot?start=connect_telegram\n")
    
    # Create a test message
    message_text = f"""
🎯 *Test Notification from Avasara!*

Hello @{telegram_username}! 👋

This is a test notification to verify your Telegram integration is working.

✅ *What this means:*
• RabbitMQ connection: Working
• Message queue: Working  
• Telegram bot: Active
• Your notification channel: Ready!

💡 *Next steps:*
You'll start receiving real opportunity notifications matching your profile.

🚀 *Powered by Avasara*
_Your AI-powered opportunity matcher_

---
_Test sent at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC_
"""
    
    print("✉️  Creating test message...")
    print(f"   Message length: {len(message_text)} characters\n")
    
    # Publish to RabbitMQ
    print("🐰 Publishing to RabbitMQ...")
    
    try:
        rabbitmq = RabbitMQService()
        
        notification_data = {
            "username": telegram_username,
            "message": message_text,
            "timestamp": datetime.utcnow().isoformat(),
            "opportunity_id": None,
            "opportunity_type": "test",
        }
        
        message = RabbitMQMessage(
            body=notification_data,
            routing_key="opportunity_notifications"
        )
        
        await rabbitmq.publish(message)
        print("   ✅ Message published to queue successfully!\n")
        
        await rabbitmq.close()
        
    except Exception as e:
        print(f"   ❌ Failed to publish message: {e}\n")
        print("💡 Troubleshooting:")
        print("   1. Check RABBITMQ_URL is set in server/.env")
        print("   2. Verify CloudAMQP credentials are correct")
        print("   3. Check network connectivity")
        return False
    
    print("⏳ Waiting for delivery...")
    print(f"   📱 Check your Telegram chat with @avasara_bot")
    print(f"   ⏱️  Should arrive in 2-5 seconds...\n")
    
    await asyncio.sleep(5)
    
    print("="*60)
    print("✅ TEST COMPLETE!")
    print("="*60)
    print("\n💬 Did you receive the message?")
    print("   YES → Your setup is working perfectly! 🎉")
    print("   NO  → Check the troubleshooting steps below:\n")
    print("🔧 Troubleshooting if message not received:")
    print("   1. Is the Telegram bot running?")
    print("      → Run: cd telegram-bot && python3 app/main.py")
    print("   2. Have you started the bot on Telegram?")
    print("      → Open: https://t.me/avasara_bot")
    print("      → Send: /start connect_telegram")
    print("   3. Check bot logs for errors")
    print("   4. Verify your telegram username matches\n")
    
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("\n❌ Usage: python test_telegram_simple.py <your_telegram_username>")
        print("   Example: python test_telegram_simple.py thatsmeadarsh\n")
        sys.exit(1)
    
    telegram_username = sys.argv[1].lstrip('@')
    asyncio.run(send_test_notification(telegram_username))

