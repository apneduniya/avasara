"""
Test script to send a live opportunity notification via Telegram.

This script:
1. Fetches a real opportunity from the database
2. Matches it with the user to get matched skills
3. Formats it using the real enriched message formatter
4. Publishes it to RabbitMQ
5. The Telegram bot consumes it and sends to your Telegram
"""
import asyncio
import sys
from datetime import datetime, timezone

# Add app to path
sys.path.insert(0, '/Users/thatsmeadarsh/myprograms/avasara/server')

from app.core.logging import logger
from app.service.core.rabbitmq import RabbitMQService
from app.schemas.rabbitmq import RabbitMQMessage, OpportunityNotification
from app.repository.users_profile import UsersProfileRepository
from app.repository.opportunity import OpportunityRepository
from app.service.opportunity.matcher import OpportunityMatcher
from app.helpers.notification.enriched_message import format_enriched_opportunity, check_location_match
from app.schemas.users_profile import UserProfileSchema
from app.schemas.opportunity import OpportunitySchema
from app.models.core.pageable import PageRequestSchema


async def test_telegram_notification(telegram_username_input: str):
    """Test sending a real opportunity notification to Telegram"""
    
    print("\n" + "="*60)
    print("🧪 TELEGRAM NOTIFICATION TEST")
    print("="*60 + "\n")
    
    # Step 1: Get your user profile by Telegram username
    print(f"📝 Step 1: Fetching user profile for @{telegram_username_input}...")
    users_repo = UsersProfileRepository()
    
    user_orm = await users_repo.get_by_telegram_username(telegram_username_input)
    
    if not user_orm:
        print(f"   ❌ No user found with Telegram username: @{telegram_username_input}")
        print("   💡 Tip: Make sure you've set your Telegram username in your profile")
        return
    
    # Convert ORM to schema for compatibility with formatters
    telegram_user = UserProfileSchema.from_orm_entity(user_orm)
    
    if not telegram_user.opportunity_delivery_channel:
        print("   ❌ User doesn't have Telegram enabled!")
        return
    
    # Handle both dict (from ORM) and OpportunityDeliveryChannel object
    channel = telegram_user.opportunity_delivery_channel
    if isinstance(channel, dict):
        if not channel.get("is_telegram"):
            print("   ❌ Telegram is not enabled for this user!")
            return
        telegram_username = channel.get("telegram_username")
        chat_id = channel.get("telegram_chat_id")
    else:
        # It's an OpportunityDeliveryChannel object
        if not channel.is_telegram:
            print("   ❌ Telegram is not enabled for this user!")
            return
        telegram_username = channel.telegram_username
        chat_id = channel.telegram_chat_id
    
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
    pageable = PageRequestSchema(page=1, size=5, sort='created_at', direction='DESC')
    opportunities = await opp_repo.get_paged_items_with_deadline(
        pageable=pageable,
    )
    
    if not opportunities or len(opportunities[0]) == 0:
        print("   ❌ No opportunities found in database!")
        return
    
    opportunity_orm = opportunities[0][0]  # Get first opportunity (ORM object)
    
    # Convert ORM to Schema (key_skills needs to be converted from string to list)
    opportunity = OpportunitySchema(
        id=opportunity_orm.id,
        title=opportunity_orm.title,
        description=opportunity_orm.description,
        platform_name=opportunity_orm.platform_name,
        company_name=opportunity_orm.company_name,
        company_logo=opportunity_orm.company_logo,
        deadline=opportunity_orm.deadline,
        key_skills=[skill.strip() for skill in opportunity_orm.key_skills.split(",")] if opportunity_orm.key_skills else [],
        opportunity_type=opportunity_orm.opportunity_type,
        location=opportunity_orm.location,
        reward_amount=opportunity_orm.reward_amount,
        currency=opportunity_orm.currency,
        know_more_link=opportunity_orm.know_more_link,
        platform_id=opportunity_orm.platform_id,
        exclusive=opportunity_orm.exclusive,
        active=opportunity_orm.active,
        is_verified=opportunity_orm.is_verified,
        is_featured=opportunity_orm.is_featured,
        created_at=opportunity_orm.created_at,
        updated_at=opportunity_orm.updated_at
    )
    
    print(f"   ✅ Found opportunity: {opportunity.title[:50]}...")
    print(f"   💰 Reward: {opportunity.reward_amount} {opportunity.currency}")
    print(f"   🏢 Platform: {opportunity.platform_name}")
    print(f"   🔗 Link: {opportunity.know_more_link[:60]}...")
    print(f"   🛠️  Skills: {', '.join(opportunity.key_skills[:5])}...")
    
    # Step 3: Match opportunity with user to get matched skills
    print("\n🔍 Step 3: Matching opportunity with user to get matched skills...")
    matcher = OpportunityMatcher()
    
    # Get matched skills for this user-opportunity pair
    matched_skills = []
    try:
        # Match the opportunity and find this user in the results
        user_skill_pairs = await matcher.match_opportunity_with_users_and_skills(opportunity)
        for matched_user, skills in user_skill_pairs:
            if matched_user.id == telegram_user.id:
                matched_skills = skills
                break
        
        if not matched_skills:
            # Fallback: manually check for skill overlap
            user_skills = telegram_user.key_skills or []
            opp_skills = opportunity.key_skills or []
            matched_skills = [skill for skill in opp_skills if skill in user_skills]
            if not matched_skills:
                # Use first few opportunity skills as fallback for testing
                matched_skills = opp_skills[:3] if opp_skills else []
        
        print(f"   ✅ Found {len(matched_skills)} matched skills: {', '.join(matched_skills[:3])}")
    except Exception as e:
        print(f"   ⚠️  Warning: Could not match skills: {e}")
        logger.error(f"Error matching skills: {e}", exc_info=True)
        print("   💡 Using opportunity skills as fallback...")
        matched_skills = opportunity.key_skills[:3] if opportunity.key_skills else []
    
    # Step 4: Format enriched notification message
    print("\n✉️  Step 4: Creating enriched notification message...")
    
    try:
        message_text = await format_enriched_opportunity(
            opportunity=opportunity,
            user=telegram_user,
            matched_skills=matched_skills
        )
        print(f"   ✅ Enriched message created ({len(message_text)} characters)")
    except Exception as e:
        print(f"   ❌ Failed to format enriched message: {e}")
        logger.error(f"Error formatting enriched message: {e}", exc_info=True)
        return
    
    # Check location match
    location_match = check_location_match(opportunity, telegram_user)
    print(f"   📍 Location match: {location_match}")
    
    # Step 5: Publish to RabbitMQ
    print("\n🐰 Step 5: Publishing to RabbitMQ...")
    
    try:
        # Check RabbitMQ connection first with timeout
        print("   🔌 Checking RabbitMQ connection...")
        from app.service.core.rabbitmq import test_rabbitmq_connection
        connection_ok = await test_rabbitmq_connection(timeout=5.0)
        if not connection_ok:
            print("   ❌ RabbitMQ connection failed!")
            print("   💡 Make sure RabbitMQ is running:")
            print("      - Local: docker-compose up rabbitmq")
            print("      - Or set RABBITMQ_URL in your .env file")
            print("      - Check if RabbitMQ is accessible at the configured host/port")
            return
        print("   ✅ RabbitMQ connection OK")
        
        rabbitmq = RabbitMQService()
        
        # Create notification using the same structure as production
        notification_data = OpportunityNotification(
            username=telegram_username,
            message=message_text,
            timestamp=datetime.now(timezone.utc).isoformat(),
            opportunity_id=opportunity.id,
            matched_skills=matched_skills,
            opportunity_type=opportunity.opportunity_type,
            location_match=location_match
        )
        
        message = RabbitMQMessage(
            body=notification_data.model_dump(),
            routing_key="opportunity_notifications",
            headers={
                "type": "telegram_notification",
                "priority": "high"
            }
        )
        
        # Publish with timeout
        print("   📤 Publishing message...")
        await asyncio.wait_for(rabbitmq.publish(message), timeout=10.0)
        print("   ✅ Message published to queue: opportunity_notifications")
        
        await rabbitmq.close()
        
    except asyncio.TimeoutError:
        print("   ❌ Publishing timed out!")
        print("   💡 RabbitMQ might be slow or unresponsive")
        logger.error("RabbitMQ publish timeout", exc_info=True)
        return
    except Exception as e:
        print(f"   ❌ Failed to publish message: {e}")
        logger.error(f"RabbitMQ publish error: {e}", exc_info=True)
        return
    
    # Step 6: Wait for delivery
    print("\n⏳ Step 6: Waiting for Telegram bot to deliver...")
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

