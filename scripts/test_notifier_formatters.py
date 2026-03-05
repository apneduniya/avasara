#!/usr/bin/env python3
"""
Test script for notifier formatters.

Two modes:
1. PREVIEW: Shows formatted messages without sending (default)
2. SEND: Actually sends notifications via the delivery system

Environment variables can be set via:
- OS environment variables (takes precedence)
- Custom config in this file (fallback)
"""

import asyncio
import argparse
import logging
import os
import sys
from datetime import timedelta
from typing import Optional

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from shared.schemas.opportunity import OpportunitySchema, JobDetails
from shared.schemas.users_profile import UserProfileSchema, OpportunityDeliveryChannel
from shared.constants.timestamp import utc_now
from shared.queues import NotificationIntentPayload
from notifier.app.formatters import FormatResolver, CompactFormat, RichFormat

# ============================================================================
# CUSTOM CONFIGURATION (used if OS env vars not set)
# ============================================================================
CUSTOM_CONFIG = {
    # A/B Testing
    "NOTIFICATION_FORMAT_AB_ENABLED": "false",  # Set to "true" to enable A/B testing
    "NOTIFICATION_FORMAT_DEFAULT": "rich",   # Default format: "compact" or "rich"
    "NOTIFICATION_FORMAT_OVERRIDE": "",        # Override format (e.g., "rich") or None
    
    # Test Data
    "TEST_USER_ID": "5611375328",
    "TEST_TELEGRAM_USERNAME": "thatsmeadarsh",  # Required for SEND mode
    "TEST_OPPORTUNITY_ID": 12345,
    
    # Delivery (for SEND mode)
    "RABBITMQ_URL": None,  # Will use default from infra.config if None
}

SKIP_CACHE = True

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_env_or_config(key: str) -> Optional[str]:
    """Get value from OS env first, then custom config."""
    return os.getenv(key) or CUSTOM_CONFIG.get(key)


def apply_custom_config_to_env():
    """Apply custom config values to OS environment if not already set.
    
    This ensures FormatResolver can read the config values since it uses os.getenv().
    """
    for key, value in CUSTOM_CONFIG.items():
        if value is not None and os.getenv(key) is None:
            os.environ[key] = str(value)


def setup_logging(verbose: bool = False):
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def create_test_opportunity(opportunity_id: Optional[int] = None) -> OpportunitySchema:
    """Create a test opportunity."""
    deadline = utc_now() + timedelta(days=5)
    
    return OpportunitySchema(
        id=opportunity_id or int(get_env_or_config("TEST_OPPORTUNITY_ID") or "12345"),
        title="Customer Support & Community Manager",
        description="Join RPC Fast as a Customer Support & Community Manager to provide technical support for Solana RPC & Data Streaming SaaS. Engage with Solana developers, troubleshoot issues, and build community relationships.",
        platform_name="superteam",
        company_name="RPC Fast",
        deadline=deadline,
        key_skills=["Blockchain", "Solana", "Customer Support", "Community Management"],
        technical_skills=["RPC", "API"],
        opportunity_type="job",
        location="Remote",
        reward_amount=108799.0,
        currency="INR",
        know_more_link="https://example.com/opportunity/12345",
        details=JobDetails(employment_type="full-time"),
        created_at=utc_now(),
        updated_at=utc_now(),
    )


def create_test_user(user_id: Optional[str] = None, telegram_username: Optional[str] = None) -> UserProfileSchema:
    """Create a test user profile."""
    return UserProfileSchema(
        id=1,
        user_id=user_id or get_env_or_config("TEST_USER_ID") or "test_user_123",
        full_name="John Doe",
        email="john@example.com",
        professional_status="employed",
        key_skills=["Blockchain", "Solana", "Customer Support"],
        technical_skills=["RPC"],
        preferred_currency="INR",
        opportunity_delivery_channel=OpportunityDeliveryChannel(
            preferred_channel="telegram",
            is_telegram=True,
            telegram_username=telegram_username or get_env_or_config("TEST_TELEGRAM_USERNAME") or "johndoe",
        ),
        created_at=utc_now(),
        updated_at=utc_now(),
    )


async def preview_formatter(
    formatter_name: str,
    formatter,
    opportunity: OpportunitySchema,
    user: UserProfileSchema,
    matched_skills: list[str],
    platform: str,
    format_variant: str | None = None,
    is_ab_test: bool = False,
):
    """Preview a formatter output without sending."""
    print(f"\n{'='*80}")
    print(f"PREVIEW: {formatter_name}")
    print(f"{'='*80}")
    print(f"Platform: {platform}")
    print(f"Format Variant: {format_variant}")
    print(f"A/B Test: {'Yes' if is_ab_test else 'No'}")
    print(f"Matched Skills: {', '.join(matched_skills)}")
    print(f"\n{'-'*80}")
    
    try:
        message, tracking_params = await formatter.format(
            opportunity=opportunity,
            user=user,
            matched_skills=matched_skills,
            platform=platform,
            format_variant=format_variant,
            is_ab_test=is_ab_test,
            location_match=True,
            skip_cache=SKIP_CACHE,
        )
        
        print("FORMATTED MESSAGE:")
        print("-" * 80)
        print(message)
        print("-" * 80)
        print("\nTRACKING PARAMS:")
        for key, value in sorted(tracking_params.items()):
            print(f"  {key:20s}: {value}")
        
        return message, tracking_params
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return None, None


async def send_notification(
    opportunity: OpportunitySchema,
    user: UserProfileSchema,
    matched_skills: list[str],
    platform: str,
    format_variant: str | None = None,
    is_ab_test: bool = False,
):
    """Actually send a notification via the delivery system."""
    print(f"\n{'='*80}")
    print("SENDING NOTIFICATION")
    print(f"{'='*80}")
    print(f"User: {user.full_name} ({user.user_id})")
    print(f"Telegram: @{user.opportunity_delivery_channel.telegram_username if user.opportunity_delivery_channel else 'None'}")
    print(f"Platform: {platform}")
    print(f"Format: {format_variant}")
    print(f"A/B Test: {'Yes' if is_ab_test else 'No'}")
    print(f"{'-'*80}")
    
    try:
        # Import delivery components
        from infra.rabbitmq import RabbitMQClient
        from notifier.app.delivery.dispatcher import DeliveryDispatcher
        
        # Get formatter
        resolver = FormatResolver()
        resolver.register(CompactFormat())
        resolver.register(RichFormat())
        formatter = resolver.get_formatter(platform, user_id=user.user_id)
        
        # Format message
        message, tracking_params = await formatter.format(
            opportunity=opportunity,
            user=user,
            matched_skills=matched_skills,
            platform=platform,
            format_variant=format_variant,
            is_ab_test=is_ab_test,
            location_match=True,
            skip_cache=SKIP_CACHE,
        )
        
        print("\nFormatted Message:")
        print("-" * 80)
        print(message)
        print("-" * 80)
        
        # Create notification payload
        payload = NotificationIntentPayload(
            user_id=user.user_id,
            opportunity_id=opportunity.id or 0,
            relevance_score=0.85,
            matched_skills=matched_skills,
            opportunity_type=opportunity.opportunity_type,
            location_match=True,
        )
        
        # Send via dispatcher
        rabbitmq = RabbitMQClient()
        dispatcher = DeliveryDispatcher(rabbitmq)
        
        print("\nSending notification...")
        dispatched_count = await dispatcher.dispatch(
            user=user,
            opportunity=opportunity,
            message_text=message,
            payload=payload,
            tracking_params=tracking_params,
        )
        
        if dispatched_count > 0:
            print(f"✅ Successfully dispatched to {dispatched_count} channel(s)")
        else:
            print("❌ Failed to dispatch notification")
        
        await rabbitmq.close()
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


async def test_preview_mode():
    """Test formatters in preview mode."""
    print("="*80)
    print("PREVIEW MODE - Testing Formatters")
    print("="*80)
    
    # Apply custom config to environment so resolver can read it
    apply_custom_config_to_env()
    
    opportunity = create_test_opportunity()
    user = create_test_user()
    matched_skills = ["Blockchain", "Solana"]
    
    # Test CompactFormat
    compact_formatter = CompactFormat()
    await preview_formatter(
        formatter_name="CompactFormat",
        formatter=compact_formatter,
        opportunity=opportunity,
        user=user,
        matched_skills=matched_skills,
        platform="telegram",
        format_variant="compact",
        is_ab_test=False,
    )
    
    # Test RichFormat
    rich_formatter = RichFormat()
    await preview_formatter(
        formatter_name="RichFormat",
        formatter=rich_formatter,
        opportunity=opportunity,
        user=user,
        matched_skills=matched_skills,
        platform="telegram",
        format_variant="rich",
        is_ab_test=True,
    )
    
    # Test FormatResolver
    print(f"\n{'='*80}")
    print("Testing FormatResolver")
    print(f"{'='*80}")
    
    resolver = FormatResolver()
    resolver.register(CompactFormat())
    resolver.register(RichFormat())
    
    test_cases = [
        ("telegram", "test_user_1", "Default (no A/B)"),
        ("telegram", "test_user_2", "Default (no A/B)"),
        ("telegram", "test_user_3", "A/B Test Enabled"),
    ]
    
    # Enable A/B testing for the last test case
    original_ab_enabled = os.getenv("NOTIFICATION_FORMAT_AB_ENABLED")
    
    for platform, user_id, description in test_cases:
        print(f"\n{'-'*80}")
        print(f"Test Case: {description}")
        print(f"User ID: {user_id}")
        
        if "A/B Test" in description:
            os.environ["NOTIFICATION_FORMAT_AB_ENABLED"] = "true"
        else:
            os.environ.pop("NOTIFICATION_FORMAT_AB_ENABLED", None)
        
        try:
            formatter = resolver.get_formatter(platform, user_id=user_id)
            variant_info = resolver.get_variant_info(user_id=user_id)
            format_variant, is_ab_test = variant_info
            
            print(f"Selected Formatter: {formatter.format_id}")
            print(f"Variant Info: {variant_info}")
            
            await preview_formatter(
                formatter_name=f"{formatter.format_id.capitalize()}Format",
                formatter=formatter,
                opportunity=opportunity,
                user=user,
                matched_skills=matched_skills,
                platform=platform,
                format_variant=format_variant,
                is_ab_test=is_ab_test,
            )
        except Exception as e:
            print(f"ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    # Restore original env
    if original_ab_enabled:
        os.environ["NOTIFICATION_FORMAT_AB_ENABLED"] = original_ab_enabled


async def test_send_mode(user_id: Optional[str] = None, telegram_username: Optional[str] = None):
    """Test sending actual notifications."""
    print("="*80)
    print("SEND MODE - Sending Real Notifications")
    print("="*80)
    
    # Apply custom config to environment so resolver can read it
    apply_custom_config_to_env()
    
    # Validate required config
    telegram_username = telegram_username or get_env_or_config("TEST_TELEGRAM_USERNAME")
    if not telegram_username:
        print("❌ ERROR: TEST_TELEGRAM_USERNAME must be set (via env or config)")
        print("   This is required to send notifications.")
        return
    
    user = create_test_user(user_id=user_id, telegram_username=telegram_username)
    opportunity = create_test_opportunity()
    matched_skills = ["Blockchain", "Solana"]
    platform = user.opportunity_delivery_channel.preferred_channel if user.opportunity_delivery_channel else "telegram"
    
    # Get format variant info
    resolver = FormatResolver()
    resolver.register(CompactFormat())
    resolver.register(RichFormat())
    
    format_variant, is_ab_test = resolver.get_variant_info(user_id=user.user_id)
    
    # Confirm before sending
    print(f"\n⚠️  WARNING: This will send a REAL notification to @{telegram_username}")
    print(f"   User ID: {user.user_id}")
    print(f"   Format: {format_variant} ({'A/B Test' if is_ab_test else 'Default'})")
    print(f"\n   Press Ctrl+C to cancel, or Enter to continue...")
    
    try:
        input()
    except KeyboardInterrupt:
        print("\n❌ Cancelled by user")
        return
    
    # Send notification
    await send_notification(
        opportunity=opportunity,
        user=user,
        matched_skills=matched_skills,
        platform=platform if platform else "telegram",
        format_variant=format_variant,
        is_ab_test=is_ab_test,
    )


def print_config_info():
    """Print current configuration."""
    print("="*80)
    print("CURRENT CONFIGURATION")
    print("="*80)
    print("\nEnvironment Variables (from OS):")
    env_vars = [
        "NOTIFICATION_FORMAT_AB_ENABLED",
        "NOTIFICATION_FORMAT_DEFAULT",
        "NOTIFICATION_FORMAT_OVERRIDE",
        "TEST_USER_ID",
        "TEST_TELEGRAM_USERNAME",
        "RABBITMQ_URL",
    ]
    for var in env_vars:
        value = os.getenv(var)
        if value:
            print(f"  {var:35s} = {value}")
        else:
            print(f"  {var:35s} = (not set)")
    
    print("\nCustom Config (from file, used if env not set):")
    for key, value in CUSTOM_CONFIG.items():
        print(f"  {key:35s} = {value}")
    
    print("\n" + "="*80)


async def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Test notifier formatters - Preview or Send notifications",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Preview mode (default)
  uv run ./scripts/test_notifier_formatters.py
  
  # Preview mode with verbose logging
  uv run ./scripts/test_notifier_formatters.py --preview --verbose
  
  # Send mode (requires TEST_TELEGRAM_USERNAME)
  uv run ./scripts/test_notifier_formatters.py --send
  
  # Send to specific user
  uv run ./scripts/test_notifier_formatters.py --send --user-id user123 --telegram-username johndoe
  
  # Enable A/B testing
  NOTIFICATION_FORMAT_AB_ENABLED=true uv run ./scripts/test_notifier_formatters.py --preview
        """
    )
    
    parser.add_argument(
        "--preview",
        action="store_true",
        default=True,
        help="Preview mode: Show formatted messages without sending (default)"
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="Send mode: Actually send notifications via delivery system"
    )
    parser.add_argument(
        "--user-id",
        type=str,
        help="User ID for testing (overrides config)"
    )
    parser.add_argument(
        "--telegram-username",
        type=str,
        help="Telegram username for send mode (overrides config)"
    )
    parser.add_argument(
        "--config",
        action="store_true",
        help="Show current configuration and exit"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    setup_logging(verbose=args.verbose)
    
    # Apply custom config to environment early so it's available everywhere
    apply_custom_config_to_env()
    
    if args.config:
        print_config_info()
        return
    
    # Determine mode
    if args.send:
        await test_send_mode(
            user_id=args.user_id,
            telegram_username=args.telegram_username
        )
    else:
        await test_preview_mode()
    
    print(f"\n{'='*80}")
    print("TEST COMPLETE")
    print(f"{'='*80}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n❌ Interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
