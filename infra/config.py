from typing import ClassVar

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator


class Config(BaseSettings):
    """Configuration class for the Avasara application.
    
    Manages application settings including project details, database configuration,
    API keys, and environment variables.
    """
    model_config: ClassVar[SettingsConfigDict] = {"extra": "allow", "env_file": ".env", "case_sensitive": True}

    # Basic details
    PROJECT_NAME: str = "Avasara"
    PROJECT_VERSION: str = "1.0.0"
    PROJECT_DESCRIPTION: str = "AI-powered real-time opportunity aggregator that gathers opportunities from various platforms and matches them to users based on their skills and profiles."

    # Backend Configuration
    ORIGINS: list[str] = ["*"]
    ALLOWED_METHODS: list[str] = ["*"]
    ALLOWED_HEADERS: list[str] = ["*"]
    ALLOWED_CREDENTIALS: bool = True

    # RabbitMQ Configuration
    RABBITMQ_HOST: str = "localhost"
    RABBITMQ_PORT: int = 5672
    RABBITMQ_USERNAME: str = "guest"
    RABBITMQ_PASSWORD: str = "guest"
    RABBITMQ_VIRTUAL_HOST: str = "/"
    RABBITMQ_EXCHANGE_NAME: str = "default_exchange"
    RABBITMQ_EXCHANGE_TYPE: str = "direct"
    RABBITMQ_URL: str = ""  # For CloudAMQP or other managed services
    RABBITMQ_QUEUE_MAX_PRIORITY: int = 10 # Maximum priority for RabbitMQ messages (0-255), lower = lower priority

    # Trending Opportunities Ranking Configuration
    TRENDING_RECENT_UPDATE_MINUTES: int = 60 * 12    # How often to update recent scores (12 hours)
    TRENDING_FULL_UPDATE_HOURS: int = 24 * 7    # How often to do full recalculation (7 days)
    TRENDING_RECENT_WINDOW_HOURS: int = 24     # How far back to consider "recent" (24 hours)
    TRENDING_BATCH_SIZE: int = 100             # Batch size for processing (100 opportunities)

    # Bot Configuration
    BOT_USERNAME: str = "avasara_bot"
    BOT_NAME: str = "Avasara"
    BOT_ID: int = 7259245296
    BOT_SECRET_KEY: str = ""  # Shared secret for HMAC signature verification
    API_URL: str = "http://localhost:8000"  # Backend API URL

    # Application Configuration
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "development"
    LOGS_DIR: str = "logs"
    LOG_FORMAT: str = "text"  # "json" or "text" - JSON format for production, text for development

    # Rate Limiting Configuration
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_STORAGE_URL: str = ""  # Redis URL for distributed rate limiting (optional)

    # Metrics Configuration
    METRICS_ENABLED: bool = False

    # PostHog Configuration
    POSTHOG_API_KEY: str = ""
    POSTHOG_HOST: str = "https://us.i.posthog.com"

    # Sentry Configuration
    SENTRY_ENABLED: bool = False
    SENTRY_DSN: str = ""

    # NOTIFICATION: Telegram Configuration
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_BOT_TIMEOUT: int = 60
    TELEGRAM_BOT_CONNECT_TIMEOUT: int = 30

    # WhatsApp (MSG91 transport) — see infra/whatsapp/msg91.py
    MSG91_AUTHKEY: str = ""
    MSG91_WHATSAPP_BASE_URL: str = "https://control.msg91.com"
    MSG91_WHATSAPP_SEND_PATH: str = "/api/v5/whatsapp/whatsapp-outbound-message/"
    MSG91_WHATSAPP_INTEGRATED_NUMBER: str = ""  # Business WA number, digits with country code (e.g. 9180...)
    MSG91_WHATSAPP_REQUEST_TIMEOUT_S: float = 30.0
    WHATSAPP_INBOUND_WEBHOOK_SECRET: str = ""  # If set, require matching X-Avasara-Webhook-Secret header or webhook_secret query param

    # Poke API push notification beta
    POKE_API_BASE_URL: str = "https://poke.com/api/v1"
    POKE_CREDENTIAL_ENCRYPTION_KEY: str = ""
    POKE_CONNECT_SEND_TEST_MESSAGE: bool = True
    POKE_RECIPE_URL: str = "https://poke.com/r/bmHg8Q0ARJu"
    
    # Discord Monitoring Configuration
    DISCORD_MONITORING_WEBHOOK_URL: str = ""
    
    # Platform Configuration (Next.js app with better-auth)
    FRONTEND_URL: str = "http://localhost:3000"  # URL of the Next.js platform app

    # APScheduler Configuration
    APSCHEDULER_RUN_ON_STARTUP: bool = False # Run immediately once on startup (Default: False)
    APSCHEDULER_ENABLED: bool = True # Enable/disable scheduler (Default: True)
    APSCHEDULER_WORKER_ID: str = "0" # Worker ID for scheduler (only worker 0 runs scheduler)

    # Database Configuration
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "avasara"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: str = "5432"
    DATABASE_URL: str = ""
    ASYNC_DATABASE_URL: str = ""
    POSTGRES_POOL_SIZE: int = 5
    POSTGRES_MAX_OVERFLOW: int = 10
    POSTGRES_POOL_RECYCLE: int = 3600
    POSTGRES_POOL_TIMEOUT: int = 30

    # LLM Configurations
    OPENAI_API_KEY: str = ""
    GOOGLE_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    # Scrape.do Configuration
    SCRAPE_DO_TOKEN: str = ""
    
    # ScrapingAnt Configuration
    SCRAPINGANT_API_KEY: str = ""

    # Currency Conversion Configuration
    CURRENCY_API_PRIMARY_URL: str = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies"
    CURRENCY_API_FALLBACK_URL: str = "https://latest.currency-api.pages.dev/v1/currencies"
    CURRENCY_CACHE_TTL: int = 60 * 60 * 24  # 24 hours in seconds (API updates daily)
    DEFAULT_CURRENCY: str = "USD"
    CURRENCY_API_TIMEOUT: int = 10  # Request timeout in seconds

    # Stats Configuration
    STATS_CACHE_TTL: int = 60 * 60 * 4  # 4 hours in seconds (cache stats to avoid repeated DB queries)

    # Redis Configuration (Upstash)
    REDIS_URL: str = ""  # Upstash connection string: redis://default:{password}@{host}:{port}
    REDIS_DEFAULT_TTL: int = 60 * 10  # 10 minutes
    REDIS_DEFAULT_VERSION: str = "v1"

    # Service Heartbeat Configuration
    SERVICE_HEARTBEAT_INTERVAL: int = 60 * 5  # 5 minutes - balances monitoring with Redis usage limits
    
    # Cache-specific TTLs (optional overrides)
    REDIS_FOR_YOU_TTL: int = 60 * 15  # 15 mins - balanced freshness and performance
    
    # Ranking Configuration
    FOR_YOU_RANKING_LIMIT: int = 1000  # Maximum number of opportunities to rank before pagination (improves performance)
    REDIS_STATS_TTL: int = 60 * 60 * 2  # 2 hours
    REDIS_USER_PROFILE_TTL: int = 60 * 30  # 30 minutes
    RANKING_RECENT_OPPORTUNITIES_LIMIT: int = 1000  # Maximum number of recent opportunities to rank
    NOTIFICATION_RELEVANCE_THRESHOLD: float = 0.2  # Minimum relevance score (0-1) required for notifications (was 0.3)
    
    # Location Filter Configuration
    GEOAPIFY_API_KEY: str = ""  # API key for Geoapify geocoding service (3k requests/day, 5 req/s free tier)
    LOCATION_FILTER_ENABLED: bool = True  # Feature flag to enable/disable location filtering
    LOCATION_GEOCODE_CACHE_TTL: int = 60 * 60 * 24 * 7  # 7 days cache TTL for geocoding results

    # Notification Format Configuration
    NOTIFICATION_FORMAT_AB_ENABLED: bool = False
    NOTIFICATION_FORMAT_DEFAULT: str = "rich"
    NOTIFICATION_FORMAT_OVERRIDE: str = ""
    # When True, notifier skips notification.intent (ranker skill-match) only; welcome_match and other flows still send.
    OPPORTUNITY_NOTIFICATIONS_PAUSED: bool = False

    # LLM Rate Limiting Configuration
    LLM_CHUNK_SIZE: int = 5  # Number of opportunities to process per LLM call (reduced from 10 to avoid truncation)
    LLM_MAX_CONCURRENT_REQUESTS: int = 1  # Maximum concurrent LLM API requests (reduced to avoid rate limits)
    LLM_MAX_RETRIES: int = 5  # Maximum retries for rate limit errors
    LLM_BASE_RETRY_DELAY: int = 2  # Base delay in seconds for exponential backoff

    def get_database_url(self) -> str:
        """
        Get the synchronous database connection URL.
        
        Returns:
            str: The database URL. If DATABASE_URL is set in environment variables,
                 returns that value. Otherwise, constructs a URL using the individual
                 PostgreSQL configuration parameters.
                 
        Example:
            >>> config.get_database_url()
            'postgresql://postgres:postgres@localhost:5432/avasara'
        """
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    def get_async_database_url(self) -> str:
        """
        Get the asynchronous database connection URL.
        
        Returns:
            str: The async database URL. If ASYNC_DATABASE_URL is set in environment variables,
                 returns that value. Otherwise, constructs a URL using the individual
                 PostgreSQL configuration parameters with asyncpg driver.
                 
        Example:
            >>> config.get_async_database_url()
            'postgresql+asyncpg://postgres:postgres@localhost:5432/avasara'
            
        Note:
            This URL is specifically formatted for use with asyncpg driver and is used
            by SQLAlchemy's async engine for asynchronous database operations.
        """
        if self.ASYNC_DATABASE_URL:
            return self.ASYNC_DATABASE_URL
        # return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}?prepared_statement_cache_size=0" # Disable prepared statement cache to avoid memory leaks
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate that log level is a valid logging level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v = v.upper()
        if v not in valid_levels:
            raise ValueError(f"Log level must be one of {valid_levels}")
        return v


config = Config()
