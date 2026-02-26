from typing import Any
from infra.config import config
from shared.constants.monitoring import MONITORING_COLORS
from infra.monitoring.discord import DiscordWebhookClient

class ScraperMonitor:
    """Scraper-specific monitoring for Pipeline health and LLM failures."""
    
    @staticmethod
    async def _send(title: str, description: str, fields: list[dict[str, Any]], color_key: str):
        async with DiscordWebhookClient() as client:
            color = MONITORING_COLORS.get(color_key, MONITORING_COLORS["ops"])
            payload = {
                "embeds": [{
                    "title": title,
                    "description": description,
                    "fields": fields,
                    "color": color,
                    "footer": {"text": f"Avasara Scraper | Env: {config.ENVIRONMENT}"}
                }]
            }
            await client.send_payload(payload)

    @staticmethod
    async def notify_scraper_summary(platform: str, new_count: int, dup_count: int, duration: str, metrics: dict[str, Any] | None = None):
        fields = [
            {"name": "Platform", "value": platform, "inline": True},
            {"name": "New", "value": str(new_count), "inline": True},
            {"name": "Duplicates", "value": str(dup_count), "inline": True},
        ]
        
        if metrics:
            fields.extend([
                {"name": "Model", "value": f"`{metrics.get('model', 'N/A')}`", "inline": True},
                {"name": "Input Tokens", "value": f"{metrics.get('input_tokens', 0):,}", "inline": True},
                {"name": "Output Tokens", "value": f"{metrics.get('output_tokens', 0):,}", "inline": True},
                {"name": "Total Tokens", "value": f"{metrics.get('total_tokens', 0):,}", "inline": True},
            ])
            
        fields.append({"name": "Duration", "value": duration, "inline": True})

        await ScraperMonitor._send(
            title="🤖 Scraper Summary",
            description=f"Scrape job finished for **{platform}**.",
            fields=fields,
            color_key="ops"
        )

    @staticmethod
    async def notify_scraper_death(platform: str, error: str):
        await ScraperMonitor._send(
            title="💀 Scraper Death",
            description=f"Critical failure in **{platform}** scraper.",
            fields=[
                {"name": "Platform", "value": platform, "inline": True},
                {"name": "Error", "value": f"```{error[:1000]}```", "inline": False},
            ],
            color_key="critical"
        )

    @staticmethod
    async def notify_api_failure(provider: str, error: str):
        await ScraperMonitor._send(
            title="🧠 LLM/API Failure",
            description=f"External API error from **{provider}**.",
            fields=[
                {"name": "Provider", "value": provider, "inline": True},
                {"name": "Error", "value": f"```{error[:1000]}```", "inline": False},
            ],
            color_key="critical"
        )
        
    @staticmethod
    async def notify_schema_change_warning(platform: str, endpoint: str, error: str):
        await ScraperMonitor._send(
            title="⚠️ Schema Change Warning",
            description=f"Model validation failed for **{platform}**. The API response may have changed.",
            fields=[
                {"name": "Platform", "value": platform, "inline": True},
                {"name": "Endpoint/Item", "value": endpoint, "inline": True},
                {"name": "Error details", "value": f"```{error[:1000]}```", "inline": False},
            ],
            color_key="warning"
        )
