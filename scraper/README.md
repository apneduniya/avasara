# Avasara Scraper Service

Standalone worker service that fetches opportunities from external platforms.

## Features

- Scheduled scraping jobs via APScheduler
- Queue-based scrape requests via RabbitMQ
- LLM-powered data extraction
- Automatic deduplication

## Running

```bash
# Development
cd scraper/app
PYTHONPATH=.:../../shared:../../infra python main.py

# Docker
docker build -f scraper/Dockerfile -t avasara-scraper .
docker run avasara-scraper
```

## Environment Variables

See `infra/config.py` for all configuration options.

## Architecture

```
scraper/
├── app/
│   ├── main.py           # Entry point
│   ├── consumers/        # RabbitMQ consumers
│   ├── scheduler/        # APScheduler jobs
│   ├── platforms/        # Platform adapters
│   ├── service/          # Business logic
│   └── repository/       # Data access
├── Dockerfile
└── requirements.txt
```
