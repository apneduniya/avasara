import unittest

import httpx

from app.clients.avasara_api import AvasaraAPIClient


class AvasaraAPIClientTests(unittest.IsolatedAsyncioTestCase):
    async def asyncTearDown(self):
        if hasattr(self, "client"):
            await self.client.aclose()

    async def test_search_forwards_all_supported_query_params(self):
        captured_request = None

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal captured_request
            captured_request = request
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "data": [{"id": 1, "title": "Backend Role"}],
                        "total_count": 1,
                        "page_size": 1,
                        "total_pages": 1,
                    },
                },
            )

        self.client = AvasaraAPIClient(base_url="https://api.example.test")
        await self.client._client.aclose()
        self.client._client = httpx.AsyncClient(
            base_url="https://api.example.test",
            transport=httpx.MockTransport(handler),
        )

        rows = await self.client.search_opportunities(
            query="backend",
            type_="job",
            location="Remote",
            remote=True,
            skills=["python", "kubernetes"],
            min_reward=1000,
            max_reward=2000,
            deadline="week",
            expired=True,
            sort_by="deadline",
            currency="inr",
            limit=50,
        )

        self.assertEqual(rows, [{"id": 1, "title": "Backend Role"}])
        self.assertIsNotNone(captured_request)
        params = captured_request.url.params
        self.assertEqual(params["page"], "1")
        self.assertEqual(params["size"], "20")
        self.assertEqual(params["q"], "backend")
        self.assertEqual(params["type"], "job")
        self.assertEqual(params["location"], "Remote")
        self.assertEqual(params["remote"], "true")
        self.assertEqual(params.get_list("skills"), ["python", "kubernetes"])
        self.assertEqual(params["min_reward"], "1000")
        self.assertEqual(params["max_reward"], "2000")
        self.assertEqual(params["deadline"], "week")
        self.assertEqual(params["expired"], "true")
        self.assertEqual(params["sort_by"], "deadline")
        self.assertEqual(params["currency"], "inr")

    async def test_get_opportunity_returns_response_data(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/opportunities/chainguard")
            return httpx.Response(200, json={"success": True, "data": {"id": 42}})

        self.client = AvasaraAPIClient(base_url="https://api.example.test")
        await self.client._client.aclose()
        self.client._client = httpx.AsyncClient(
            base_url="https://api.example.test",
            transport=httpx.MockTransport(handler),
        )

        self.assertEqual(await self.client.get_opportunity("chainguard"), {"id": 42})


if __name__ == "__main__":
    unittest.main()
