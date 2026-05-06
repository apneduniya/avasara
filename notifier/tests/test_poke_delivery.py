import unittest
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx

from app.delivery.poke import PokeDeliveryHandler
from shared.queues import NotificationIntentPayload
from shared.schemas.opportunity import OpportunitySchema
from shared.schemas.users_profile import OpportunityDeliveryChannel, UserProfileSchema


class _Credential:
    encrypted_api_key = "encrypted-key"


class _Response:
    def __init__(self, status_code: int, body: dict[str, Any] | None = None) -> None:
        self.status_code = status_code
        self._body = body or {}
        self.content = b"{}"

    def json(self) -> dict[str, Any]:
        return self._body


class _AsyncClient:
    last_post: dict[str, Any] | None = None
    response = _Response(200, {"success": True})

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.base_url = kwargs.get("base_url")

    async def __aenter__(self) -> "_AsyncClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        return None

    async def post(self, url: str, **kwargs: Any) -> _Response:
        _AsyncClient.last_post = {"base_url": self.base_url, "url": url, **kwargs}
        return self.response


def _user() -> UserProfileSchema:
    return UserProfileSchema(
        user_id="user_1",
        full_name="Ada",
        email="ada@example.test",
        professional_status="employed",
        key_skills=["Python"],
        opportunity_delivery_channel=OpportunityDeliveryChannel(
            preferred_channel="poke",
            is_poke=True,
            poke_key_hint="pk...1234",
        ),
    )


def _opportunity() -> OpportunitySchema:
    return OpportunitySchema(
        id=123,
        title="Backend Engineer",
        description="Build APIs",
        platform_name="Careers",
        company_name="Avasara",
        deadline=datetime(2026, 6, 1, tzinfo=timezone.utc),
        key_skills=["Python", "Postgres"],
        opportunity_type="job",
        location="Remote",
        reward_amount=160000,
        reward_type="salary",
        currency="USD",
        know_more_link="https://example.test/job",
        slug="backend-engineer",
    )


def _payload() -> NotificationIntentPayload:
    return NotificationIntentPayload(
        user_id="user_1",
        opportunity_id=123,
        relevance_score=0.91,
        matched_skills=["Python"],
        opportunity_type="job",
        location_match=True,
    )


class PokeDeliveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        _AsyncClient.last_post = None
        _AsyncClient.response = _Response(200, {"success": True})

    async def test_posts_expected_poke_payload(self):
        handler = PokeDeliveryHandler()
        handler.credentials.get_active_by_user_id = AsyncMock(return_value=_Credential())  # type: ignore[method-assign]

        with patch("app.delivery.poke.decrypt_poke_api_key", return_value="poke-secret"):
            with patch("app.delivery.poke.httpx.AsyncClient", _AsyncClient):
                delivered = await handler.deliver(
                    _user(),
                    _opportunity(),
                    "Matches your Python profile",
                    _payload(),
                    {"format_id": "compact"},
                )

        self.assertTrue(delivered)
        self.assertIsNotNone(_AsyncClient.last_post)
        posted = _AsyncClient.last_post or {}
        self.assertEqual(posted["url"], "/inbound/api-message")
        self.assertEqual(posted["headers"]["Authorization"], "Bearer poke-secret")
        body = posted["json"]
        self.assertEqual(body["source"], "avasara_realtime")
        self.assertEqual(body["opportunity"]["ref"], "backend-engineer")
        self.assertEqual(body["opportunity"]["title"], "Backend Engineer")
        self.assertIn("utm_source=poke", body["opportunity"]["link"])
        self.assertIn("notification_id=", body["opportunity"]["link"])

    async def test_credential_rejection_marks_error_without_success(self):
        handler = PokeDeliveryHandler()
        handler.credentials.get_active_by_user_id = AsyncMock(return_value=_Credential())  # type: ignore[method-assign]
        handler.credentials.mark_error = AsyncMock()  # type: ignore[method-assign]
        _AsyncClient.response = _Response(401, {"success": False})

        with patch("app.delivery.poke.decrypt_poke_api_key", return_value="poke-secret"):
            with patch("app.delivery.poke.httpx.AsyncClient", _AsyncClient):
                delivered = await handler.deliver(_user(), _opportunity(), "message", _payload())

        self.assertFalse(delivered)
        handler.credentials.mark_error.assert_awaited_once()  # type: ignore[attr-defined]

    async def test_rate_limit_and_timeout_leave_credential_active(self):
        handler = PokeDeliveryHandler()
        handler.credentials.get_active_by_user_id = AsyncMock(return_value=_Credential())  # type: ignore[method-assign]
        handler.credentials.mark_error = AsyncMock()  # type: ignore[method-assign]
        _AsyncClient.response = _Response(429, {"success": False})

        with patch("app.delivery.poke.decrypt_poke_api_key", return_value="poke-secret"):
            with patch("app.delivery.poke.httpx.AsyncClient", _AsyncClient):
                delivered = await handler.deliver(_user(), _opportunity(), "message", _payload())

        self.assertFalse(delivered)
        handler.credentials.mark_error.assert_not_awaited()  # type: ignore[attr-defined]

        with patch("app.delivery.poke.decrypt_poke_api_key", return_value="poke-secret"):
            with patch(
                "app.delivery.poke.httpx.AsyncClient",
                side_effect=httpx.TimeoutException("timeout"),
            ):
                delivered = await handler.deliver(_user(), _opportunity(), "message", _payload())

        self.assertFalse(delivered)
        handler.credentials.mark_error.assert_not_awaited()  # type: ignore[attr-defined]


if __name__ == "__main__":
    unittest.main()
