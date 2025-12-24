from enum import Enum
from typing import List

from app.service.core.api import APIService, ApiRoute
from app.core.logging import logger
from app.config.settings import config


class ScrapingAntAPIRoutes(Enum):
    BASE = "https://api.scrapingant.com/v2"
    GENERAL = "/general"


class ScrapingAntAPIService(APIService):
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
            base_url=ScrapingAntAPIRoutes.BASE,
            headers=headers,
            max_requests_per_minute=max_requests_per_minute,
            retry_attempts=retry_attempts,
            retry_backoff_factor=retry_backoff_factor,
            retry_status_codes=retry_status_codes
        )

        self.api_key = config.SCRAPINGANT_API_KEY
        self.target_base_url = base_url.value

        if not self.api_key:
            logger.error(
                f"❌ Missing API Key | Service: ScrapingAntAPIService | "
                f"Error: SCRAPINGANT_API_KEY environment variable not set | "
                f"Action: Set SCRAPINGANT_API_KEY in environment"
            )
            raise ValueError("ScrapingAntAPIService API key is required. Set it via constructor or set_key() method")


    def get(self, url: ApiRoute, params: dict | None = None, slug: str | None = None, browser: bool = False) -> dict:
        """
        Make a GET request to the API via ScrapingAnt
        
        Args:
            url: The API route enum
            params: Additional query parameters for the target URL
            slug: Optional slug to append to the URL path
            browser: Whether to use browser rendering (default: False)
            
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
        
        # ScrapingAnt API params
        scraping_params = {
            "url": target_url,
            "x-api-key": self.api_key,
            "browser": str(browser).lower()
        }

        logger.debug(
            f"🌐 Scraping via ScrapingAnt | Service: {self.service_name} | "
            f"Target URL: {target_url} | Browser: {browser}"
        )
        return super().get(ScrapingAntAPIRoutes.GENERAL, params=scraping_params)

