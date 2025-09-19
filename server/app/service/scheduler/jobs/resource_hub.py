import typing as t

from app.core.logging import logger
from app.config.settings import config

from app.helpers.notification.telegram_message import format_opportunity

from app.service.core.resource_hub import ResourceHub
from app.service.opportunity.data import OpportunityService
from app.service.opportunity.matcher import OpportunityMatcher
from app.utils.telegram_publisher import TelegramPublisher


opportunity_matcher = OpportunityMatcher()
opportunity_service = OpportunityService()


async def create_resource_hub_background_job(resource_hub_class: t.Type[ResourceHub]):
    """
    Background job for resource hub schedulers that fetches and processes opportunities
    
    Args:
        resource_hub_class (Type[ResourceHub]): The resource hub class to process
    """
    logger.info(f"Starting background job for {resource_hub_class.__name__}")
    
    try:
        # Initialize services
        hub = resource_hub_class()

        # Fetch and generate opportunities - remove existing opportunities from the list.
        hub.fetch()
        await hub.remove_existing_opportunities()

        opportunities = await hub.generate_opportunity()
        if opportunities is None:
            logger.warning("No opportunities found")
            return
        
        logger.info(f"Generated {len(opportunities)} opportunities")

        # Save opportunities to database
        await opportunity_service.save_multiple(opportunities)

        # Process each opportunity
        for opportunity in opportunities:
            try:
                # Match opportunity with capable users
                capable_users = await opportunity_matcher.match_opportunity_with_users_by_key_skills(opportunity)

                if config.ENVIRONMENT == "development":
                    print("-"*100)
                    print("Opportunity Title: ", opportunity.title)
                    print("Opportunity Key Skills: ", opportunity.key_skills)
                    print(" - " * 20)
                    for user in capable_users:
                        print("Capable User: ", user.opportunity_delivery_channel.telegram_username)
                        print(" - " * 20)
                    print("-"*100)
                
                # Publish opportunity data to Telegram Bot Server
                for user in capable_users:
                    publisher = TelegramPublisher()

                    try:
                        await publisher.send_notification(
                            username=user.opportunity_delivery_channel.telegram_username,
                            message=format_opportunity(opportunity)
                        )
                    except Exception as e:
                        logger.error(f"Error sending notification to {user.opportunity_delivery_channel.telegram_username}: {e}")

                    finally:
                        await publisher.close()
                
                logger.debug(f"Processed opportunity: {opportunity.title}")
                logger.debug(f"Found {len(capable_users)} capable users")
                
            except Exception as e:
                logger.error(f"Error processing opportunity {opportunity.title}: {e}")
                continue

        logger.info(f"Completed background job for {resource_hub_class.__name__}")
        
    except Exception as e:
        logger.error(f"Error in resource hub background job: {e}")
        raise 