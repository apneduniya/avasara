from enum import Enum
from typing import List

from app.service.core.api import APIService, ApiRoute
from app.core.logging import logger
from app.config.settings import config


class ScrapeDoAPIRoutes(Enum):
    BASE = "http://api.scrape.do"

    SCRAPE = ""  # Scrape.do uses the base URL directly


class ScrapeDoAPIService(APIService):
    def __init__(
        self,
        service_name: str,
        base_url: ApiRoute,
        headers: dict | None = None,
        max_requests_per_minute: int = 60,
        retry_attempts: int = 5,
        retry_backoff_factor: float = 1.0,
        retry_status_codes: List[int] = [429, 500, 502, 503, 504]
    ):
        super().__init__(
            service_name=service_name,
            base_url=ScrapeDoAPIRoutes.BASE,
            headers=headers,
            max_requests_per_minute=max_requests_per_minute,
            retry_attempts=retry_attempts,
            retry_backoff_factor=retry_backoff_factor,
            retry_status_codes=retry_status_codes
        )

        self.api_token = config.SCRAPE_DO_TOKEN
        self.target_base_url = base_url.value

        if not self.api_token:
            logger.error(
                f"❌ Missing API Token | Service: ScrapeDoAPIService | "
                f"Error: SCRAPE_DO_TOKEN environment variable not set | "
                f"Action: Set SCRAPE_DO_TOKEN in environment"
            )
            raise ValueError("ScrapeDoAPIService API token is required. Set it via constructor or set_token() method")


    def get(self, url: ApiRoute, params: dict | None = None, slug: str | None = None) -> dict:
        """
        Make a GET request to the API
        
        Args:
            url: The API route enum
            params: Additional query parameters
            slug: Optional slug to append to the URL path
            
        Returns:
            Response data as dictionary
        """
        # Construct the target URL
        if slug:
            target_url = f"{self.target_base_url}{url.value}/{slug}"
        else:
            target_url = self.target_base_url + url.value
        
        # Add query parameters to the target URL if provided
        if params:
            import urllib.parse
            query_string = urllib.parse.urlencode(params)
            target_url = f"{target_url}?{query_string}"
        
        # Scrape.do API params
        scrape_params = {
            "token": self.api_token,
            "url": target_url
        }

        logger.debug(
            f"🌐 Scraping via Scrape.do | Service: {self.service_name} | "
            f"Target URL: {target_url}"
        )
        return super().get(ScrapeDoAPIRoutes.SCRAPE, params=scrape_params)
