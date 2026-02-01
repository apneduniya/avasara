"""
Queue/Event name constants for RabbitMQ routing.

All services should import queue names from here to ensure consistency.
Never hardcode queue names in services.
"""

# Scraping Events
SCRAPE_RESOURCE_HUB = "scrape.resource_hub"
SCRAPE_RESOURCE_HUB_DLQ = "scrape.resource_hub_dlq"

# Ranking Events
RANK_OPPORTUNITY = "rank.opportunity"
RANK_OPPORTUNITY_DLQ = "rank.opportunity_dlq"

# Notification Events
NOTIFICATION_INTENT = "notification.intent"
NOTIFICATION_INTENT_DLQ = "notification.intent_dlq"

OPPORTUNITY_NOTIFICATIONS = "opportunity_notifications"
OPPORTUNITY_NOTIFICATIONS_DLQ = "opportunity_notifications_dlq"

# Background Processing Events
BACKGROUND_PROCESS_FEEDBACK = "background.process_feedback"
BACKGROUND_PROCESS_FEEDBACK_DLQ = "background.process_feedback_dlq"

BACKGROUND_RECOMPUTE_FOR_USER = "background.recompute_for_user"
BACKGROUND_RECOMPUTE_FOR_USER_DLQ = "background.recompute_for_user_dlq"

BACKGROUND_WELCOME_MATCH = "background.welcome_match"
BACKGROUND_WELCOME_MATCH_DLQ = "background.welcome_match_dlq"

# All queue names for easy iteration
ALL_QUEUES = [
    SCRAPE_RESOURCE_HUB,
    RANK_OPPORTUNITY,
    NOTIFICATION_INTENT,
    OPPORTUNITY_NOTIFICATIONS,
    BACKGROUND_PROCESS_FEEDBACK,
    BACKGROUND_RECOMPUTE_FOR_USER,
    BACKGROUND_WELCOME_MATCH,
]

ALL_DLQ_QUEUES = [
    SCRAPE_RESOURCE_HUB_DLQ,
    RANK_OPPORTUNITY_DLQ,
    NOTIFICATION_INTENT_DLQ,
    OPPORTUNITY_NOTIFICATIONS_DLQ,
    BACKGROUND_PROCESS_FEEDBACK_DLQ,
    BACKGROUND_RECOMPUTE_FOR_USER_DLQ,
    BACKGROUND_WELCOME_MATCH_DLQ,
]
