import logging
from typing import Any, cast
from uuid import uuid4

import httpx

from infra.config import config
from shared.constants.timestamp import UTCDateTime
from shared.queues import NotificationIntentPayload
from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import UserProfileSchema
from shared.utils.currency import CurrencyFormatter
from shared.utils.opportunity_link import get_custom_opportunity_link
from shared.utils.poke_credentials import PokeCredentialConfigError, decrypt_poke_api_key
from app.repository.user_poke_credential import UserPokeCredentialRepository
from .base import BaseDeliveryHandler

logger = logging.getLogger(__name__)


class PokeDeliveryHandler(BaseDeliveryHandler):
    """Delivers high-fit opportunity alerts to Poke via user-provided V2 API keys."""

    def __init__(self) -> None:
        self.credentials = UserPokeCredentialRepository()
        self.base_url = config.POKE_API_BASE_URL.rstrip("/")
        self.timeout = httpx.Timeout(8.0, connect=2.0)

    async def deliver(
        self,
        user: UserProfileSchema,
        opportunity: OpportunitySchema | None,
        message_text: str,
        payload: NotificationIntentPayload,
        tracking_params: dict[str, str] | None = None,
    ) -> bool:
        delivery_channel = user.opportunity_delivery_channel
        if not delivery_channel or not delivery_channel.is_poke:
            logger.debug("Poke not enabled for user %s", user.user_id)
            return False
        if opportunity is None:
            logger.debug("Poke delivery skipped for user %s: no opportunity context", user.user_id)
            return False

        credential = await self.credentials.get_active_by_user_id(user.user_id)
        if credential is None:
            logger.debug("Poke delivery skipped for user %s: no active credential", user.user_id)
            return False

        try:
            api_key = decrypt_poke_api_key(cast(str, credential.encrypted_api_key))
        except PokeCredentialConfigError as e:
            logger.error("Poke credential encryption is not configured: %s", e)
            return False
        except Exception as e:
            logger.warning("Failed to decrypt Poke credential for user %s: %s", user.user_id, e)
            await self.credentials.mark_error(user.user_id, "Failed to decrypt stored Poke API key")
            return False

        notification_id = str(uuid4())
        poke_payload = self._build_poke_payload(
            notification_id=notification_id,
            opportunity=opportunity,
            message_text=message_text,
            payload=payload,
            tracking_params=tracking_params or {},
        )

        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout) as client:
                response = await client.post(
                    "/inbound/api-message",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json=poke_payload,
                )
        except httpx.TimeoutException:
            logger.warning("Poke delivery timed out for user %s", user.user_id)
            return False
        except httpx.HTTPError as e:
            logger.warning("Poke delivery failed for user %s: %s", user.user_id, e)
            return False

        if response.status_code in {401, 403}:
            await self.credentials.mark_error(user.user_id, f"Poke API returned HTTP {response.status_code}")
            logger.warning("Poke credential rejected for user %s", user.user_id)
            return False
        if response.status_code == 429:
            logger.warning("Poke rate limited user %s", user.user_id)
            return False
        if response.status_code >= 400:
            logger.warning("Poke delivery returned HTTP %s for user %s", response.status_code, user.user_id)
            return False

        body: dict[str, Any] = response.json() if response.content else {}
        if body.get("success") is not True:
            logger.warning("Poke delivery response was not successful for user %s", user.user_id)
            return False

        logger.info("Poke notification delivered for user %s", user.user_id)
        return True

    def _build_poke_payload(
        self,
        *,
        notification_id: str,
        opportunity: OpportunitySchema,
        message_text: str,
        payload: NotificationIntentPayload,
        tracking_params: dict[str, str],
    ) -> dict[str, Any]:
        link_tracking = {
            **tracking_params,
            "utm_source": "poke",
            "utm_medium": "notification",
            "utm_campaign": "skill_match",
            "notification_id": notification_id,
            "opportunity_id": str(opportunity.id or payload.opportunity_id),
        }
        opportunity_link = get_custom_opportunity_link(
            opportunity_id=cast(int | None, opportunity.id),
            title=opportunity.title,
            slug=opportunity.slug,
            tracking_params=link_tracking,
        )

        return {
            "message": (
                "Avasara found a high-fit opportunity. Send me a concise alert with title, "
                "organization, reward/deadline if known, why it matches me, and the link. "
                "Do not schedule this as a recurring check. Do not invent missing data."
            ),
            "source": "avasara_realtime",
            "notification_id": notification_id,
            "opportunity": {
                "ref": opportunity.slug or str(opportunity.id or payload.opportunity_id),
                "title": opportunity.title,
                "organization": opportunity.company_name or opportunity.platform_name or "not listed",
                "type": opportunity.opportunity_type,
                "reward": self._reward_text(opportunity),
                "deadline": self._deadline_text(opportunity.deadline),
                "matched_skills": payload.matched_skills,
                "why_it_matches": self._why_it_matches(message_text, payload.matched_skills),
                "link": opportunity_link,
            },
        }

    def _reward_text(self, opportunity: OpportunitySchema) -> str:
        if opportunity.formatted_reward_amount:
            reward = opportunity.formatted_reward_amount
        elif opportunity.reward_amount and opportunity.currency:
            reward = CurrencyFormatter.format_amount(opportunity.reward_amount, opportunity.currency)
        else:
            return "not listed"

        if opportunity.reward_type:
            return f"{reward} {opportunity.reward_type}"
        return reward

    def _deadline_text(self, deadline: UTCDateTime | None) -> str:
        if deadline is None:
            return "not listed"
        return deadline.date().isoformat()

    def _why_it_matches(self, message_text: str, matched_skills: list[str]) -> str:
        if matched_skills:
            return "Matches your profile on " + ", ".join(matched_skills[:5])
        return message_text or "High fit based on your Avasara profile"
