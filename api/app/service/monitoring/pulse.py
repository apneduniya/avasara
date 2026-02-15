from typing import Any
from infra.config import config
from shared.constants.monitoring import MONITORING_COLORS
from infra.monitoring.discord import DiscordWebhookClient


class APIMonitor:
    """API-specific monitoring for User Growth and Feedback."""
    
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
                    "footer": {"text": f"Avasara API | Env: {config.ENVIRONMENT}"}
                }]
            }
            await client.send_payload(payload)

    @staticmethod
    async def notify_onboarding(email: str, skills: list[str], professional_status: str, location: str):
        await APIMonitor._send(
            title="🚀 New User Onboarded",
            description=f"User **{email}** just finished profile setup.",
            fields=[
                {"name": "Email", "value": email, "inline": True},
                {"name": "Professional Status", "value": professional_status, "inline": True},
                {"name": "Location", "value": location, "inline": True},
                {"name": "Skills", "value": ", ".join(skills) if skills else "None", "inline": False},
            ],
            color_key="growth"
        )

    @staticmethod
    async def notify_invite_loop(new_email: str, inviter_email: str, code: str):
        await APIMonitor._send(
            title="🔗 Invite Loop Spin",
            description="A new user joined via an invite code!",
            fields=[
                {"name": "New User", "value": new_email, "inline": True},
                {"name": "Invited By", "value": inviter_email, "inline": True},
                {"name": "Code", "value": code, "inline": True},
            ],
            color_key="growth"
        )

    @staticmethod
    async def notify_feedback(email: str, title: str, action: str):
        await APIMonitor._send(
            title="💎 User Feedback",
            description=f"User **{email}** interacted with an opportunity.",
            fields=[
                {"name": "Action", "value": action.upper(), "inline": True},
                {"name": "Opportunity", "value": title, "inline": True},
                {"name": "User", "value": email, "inline": False},
            ],
            color_key="product"
        )
