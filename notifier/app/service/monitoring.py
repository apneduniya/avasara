from typing import Any
from infra.config import config
from shared.constants.monitoring import MONITORING_COLORS
from infra.monitoring.discord import DiscordWebhookClient


class NotifierMonitor:
    """Notifier-specific monitoring for delivery tracking."""
    
    @staticmethod
    async def _send(title: str, description: str, fields: list[dict[str, Any]], color_key: str):
        async with DiscordWebhookClient() as client:
            color = MONITORING_COLORS.get(color_key, MONITORING_COLORS["product"])
            payload = {
                "embeds": [{
                    "title": title,
                    "description": description,
                    "fields": fields,
                    "color": color,
                    "footer": {"text": f"Avasara Notifier | Env: {config.ENVIRONMENT}"}
                }]
            }
            await client.send_payload(payload)

    @staticmethod
    async def notify_notification_sent(email: str, title: str):
        await NotifierMonitor._send(
            title="🔔 Notification Sent",
            description="A user was notified about a match.",
            fields=[
                {"name": "User", "value": email, "inline": True},
                {"name": "Opportunity", "value": title, "inline": True},
            ],
            color_key="product"
        )
