# Avasara Scraper Service

Scraping service that fetches opportunities from external platforms.

## Responsibilities

- **Consume Scrape Queue** - Listen to `scrape.resource_hub` queue
- **Fetch Opportunities** - Scrape external platforms (Superteam, Luma, Karma)
- **Parse & Normalize** - Clean and structure data
- **Deduplicate** - Avoid duplicate opportunities
- **Save to Database** - Store opportunities
- **Publish to Rank Queue** - Trigger ranking for new opportunities

## Does NOT

- Rank opportunities
- Match users
- Send notifications
- Handle API requests

## Platforms

### Superteam
- Bounty listings
- Interval: 12 hours

### Luma
- Event calendar
- Interval: 6 hours

### Karma
- Grant opportunities
- Interval: 24 hours

## Queue Consumption

### Input
- `scrape.resource_hub` - Scrape requests from scheduler or manual triggers

### Output
- `rank.opportunity` - New opportunities to be ranked

## Scheduler

Runs periodic scraping jobs:
- Publishes to `scrape.resource_hub` queue
- Each platform has its own interval
- Configurable via environment variables

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://...
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=avasara

# RabbitMQ
RABBITMQ_URL=amqps://...
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USERNAME=guest
RABBITMQ_PASSWORD=guest

# Scraping
SCRAPE_DO_TOKEN=...
SCRAPINGANT_API_KEY=...

# Scheduler
APSCHEDULER_ENABLED=true
APSCHEDULER_RUN_ON_STARTUP=false
```

## Running Locally

```bash
# Install dependencies
pip install -r requirements.txt
pip install -e ../shared
pip install -e ../infra

# Set environment variables
export DATABASE_URL="postgresql+asyncpg://..."
export RABBITMQ_URL="amqps://..."
export SCRAPINGANT_API_KEY="..."

# Run
cd app
python main.py
```

## Docker

```bash
# Build
docker build -t avasara-scraper -f scraper/Dockerfile .

# Run
docker run --env-file .env avasara-scraper
```

## Architecture

```
Scheduler
    ↓
scrape.resource_hub queue
    ↓
Scraper Service (this)
    ↓
├─→ External Platforms (fetch)
├─→ Database (save)
└─→ rank.opportunity queue
```

## Flow

1. **Scheduler** publishes scrape request to `scrape.resource_hub`
2. **Consumer** receives message
3. **Resource Hub** fetches data from external platform
4. **Parser** cleans and normalizes data
5. **Repository** saves to database (deduplicates)
6. **Publisher** sends to `rank.opportunity` queue for each new opportunity

## Adding New Platforms

1. Create new ResourceHub class in `scraper/app/platforms/`
2. Implement `fetch()` method
3. Register in `main.py`
4. Add to scheduler in `resource_hub_scheduler.py`
