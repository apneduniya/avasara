import typing as t
from sqlalchemy.exc import OperationalError

from app.core.logging import logger
from app.config.settings import config


from app.helpers.notification.enriched_message import format_enriched_opportunity

from app.service.core.resource_hub import ResourceHub
from app.service.opportunity.data import OpportunityService
from app.service.opportunity.matcher import OpportunityMatcher
from app.utils.telegram_publisher import TelegramPublisher
from app.utils.sentry import (
    get_monitor_slug,
    start_sentry_checkin,
    report_sentry_checkin,
)


opportunity_matcher = OpportunityMatcher()
opportunity_service = OpportunityService()


async def create_resource_hub_background_job(resource_hub_class: t.Type[ResourceHub]):
    """
    Background job for resource hub schedulers that fetches and processes opportunities
    
    Args:
        resource_hub_class (Type[ResourceHub]): The resource hub class to process
    """
    # Initialize hub instance
    hub = resource_hub_class()
    monitor_slug = get_monitor_slug(resource_hub_class)
    
    # Sentry cron monitoring (only in production)
    check_in_id = start_sentry_checkin(monitor_slug, hub.interval_time)
    
    logger.info(
        f"▶️  Job Started | Hub: {resource_hub_class.__name__} | "
        f"Action: Fetch → Filter → Transform → Process"
    )
    
    try:

        # Fetch and generate opportunities - remove existing opportunities from the list.
        hub.fetch()
        
        # Try to remove existing opportunities, but handle database connection errors gracefully
        try:
            await hub.remove_existing_opportunities()
        except (OperationalError, OSError) as db_error:
            logger.error(
                f"❌ Database Error | Hub: {resource_hub_class.__name__} | "
                f"Operation: Remove duplicates | Error: {str(db_error)[:200]}"
            )
            logger.warning(
                f"⚠️  Skipping Duplicate Check | May create duplicates | Continuing..."
            )
            # Continue processing even if we can't check for existing opportunities

        opportunities = await hub.generate_opportunity()
        if opportunities is None:
            logger.warning(
                f"⚠️  No Opportunities | Hub: {resource_hub_class.__name__} | "
                f"Status: Job complete (nothing to save)"
            )
            # Report success to Sentry (no opportunities is a valid completion)
            report_sentry_checkin(check_in_id, monitor_slug, "ok")
            return
        
        logger.info(
            f"💾 Saving to Database | Hub: {resource_hub_class.__name__} | "
            f"Opportunities: {len(opportunities)}"
        )

        # Save opportunities to database - handle connection errors gracefully
        try:
            await opportunity_service.save_multiple(opportunities)
        except (OperationalError, OSError) as db_error:
            logger.error(
                f"❌ Database Save Failed | Hub: {resource_hub_class.__name__} | "
                f"Lost: {len(opportunities)} opportunities | Error: {str(db_error)[:200]} | "
                f"Action: Check database connection"
            )
            # Report error to Sentry
            report_sentry_checkin(check_in_id, monitor_slug, "error")
            return  # Exit early if we can't save to database

        # Process each opportunity
        for opportunity in opportunities:
            try:
                # Match opportunity with capable users and get matched skills
                user_skill_pairs = await opportunity_matcher.match_opportunity_with_users_and_skills(opportunity)
                
                # Send enriched notifications to matched users
                publisher = TelegramPublisher()
                try:
                    for user, matched_skills in user_skill_pairs:
                        # Only send to users with Telegram enabled
                        if not user.opportunity_delivery_channel or not user.opportunity_delivery_channel.telegram_username:
                            continue
                        
                        try:
                            # Format enriched notification
                            enriched_message = format_enriched_opportunity(
                                opportunity,
                                user,
                                matched_skills
                            )
                            
                            # Check location match (only city is used for opportunity filtering)
                            location_match = False
                            if opportunity.location:
                                opp_location = opportunity.location.lower().strip()
                                if opp_location == "remote":
                                    location_match = True
                                else:
                                    user_city = (user.city or "").lower().strip() if user.city else ""
                                    if user_city and (user_city in opp_location or opp_location in user_city):
                                        location_match = True
                            
                            # Send notification with enriched data
                            await publisher.send_notification(
                                username=user.opportunity_delivery_channel.telegram_username,
                                message=enriched_message,
                                opportunity_id=opportunity.id,
                                matched_skills=matched_skills,
                                opportunity_type=opportunity.opportunity_type,
                                location_match=location_match
                            )
                            
                            # Track notification sent event (PostHog)
                            try:
                                from app.utils.posthog_client import track_notification_sent, track_first_notification
                                from datetime import datetime, timezone
                                
                                # Track notification sent
                                await track_notification_sent(
                                    user_id=user.user_id,
                                    opportunity_id=opportunity.id,
                                    opportunity_type=opportunity.opportunity_type,
                                    matched_skills=matched_skills,
                                    telegram_username=user.opportunity_delivery_channel.telegram_username,
                                )
                                
                                # Track TTFVN: Check if this is user's first notification
                                # We'll use PostHog's event history to determine if this is first
                                # For now, calculate days since signup if user.created_at exists
                                if hasattr(user, 'created_at') and user.created_at:
                                    days_since_signup = (datetime.now(timezone.utc) - user.created_at).total_seconds() / 86400
                                    # If less than 1 day, likely first notification
                                    if days_since_signup < 1.0:
                                        await track_first_notification(
                                            user_id=user.user_id,
                                            opportunity_id=opportunity.id,
                                            days_since_signup=days_since_signup,
                                        )
                            except Exception as e:
                                logger.warning(f"Failed to track PostHog event for notification: {e}")
                            
                            logger.info(
                                f"Sent enriched notification to {user.opportunity_delivery_channel.telegram_username} "
                                f"for opportunity: {opportunity.title}"
                            )
                        except Exception as e:
                            logger.error(
                                f"Error sending notification to {user.opportunity_delivery_channel.telegram_username}: {e}",
                                exc_info=True
                            )
                finally:
                    await publisher.close()
                
                logger.debug(f"Processed opportunity: {opportunity.title}")
                logger.debug(f"Found {len(user_skill_pairs)} capable users")
                
            except Exception as e:
                logger.error(f"Error processing opportunity {opportunity.title}: {e}")
                continue

        logger.info(
            f"✅ Job Complete | Hub: {resource_hub_class.__name__} | "
            f"Processed: {len(opportunities)} opportunities | Status: Success"
        )
        
        # Report success to Sentry
        report_sentry_checkin(check_in_id, monitor_slug, "ok")
        
    except (OperationalError, OSError) as db_error:
        logger.error(
            f"❌ Job Failed (Database) | Hub: {resource_hub_class.__name__} | "
            f"Error: {str(db_error)[:200]} | Retry: Next scheduled run"
        )
        
        # Report error to Sentry
        report_sentry_checkin(check_in_id, monitor_slug, "error")
        
        # Don't re-raise database connection errors - let the scheduler retry on next run
    except Exception as e:
        logger.error(
            f"❌ Job Failed | Hub: {resource_hub_class.__name__} | "
            f"Error: {str(e)[:300]}"
        )
        
        # Report error to Sentry
        report_sentry_checkin(check_in_id, monitor_slug, "error")
        
        raise  # Re-raise other exceptions 