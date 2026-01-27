# Avasara Ranker Service

**Core ranking computation service** - the single source of truth for all opportunity rankings in Avasara.

## Responsibilities

- **Compute relevance scores** using multi-factor algorithm
- **Persist complete user rankings** to database tables
- **Process ranking requests** from scraper and background-tasks
- **Emit notification intents** for matched users
- **Handle both opportunity-specific and user-specific** ranking requests

## Architecture Principles

- **Write-time ranking** - Rankings computed asynchronously and persisted
- **Single source of ranking truth** - All ranking logic lives here
- **Event-driven processing** - Consumes from `rank.opportunity` queue
- **Priority-based processing** - Scrape > feedback > profile changes

## Queue Processing

### Input: `rank.opportunity`
- **Opportunity-specific**: New opportunity scraped → rank for all matching users
- **User-specific**: Profile/feedback change → recompute user's complete ranking

### Output: `notification.intent`
- Emitted for users who match new opportunities
- Contains relevance scores and matched skills

## Database Tables (Owned by Ranker)

### `user_rank_snapshots`
- Tracks ranking freshness per user
- One row per user with last_computed_at timestamp

### `user_opportunity_rankings` 
- Stores complete ranked opportunity lists per user
- Ordered by rank_position with relevance scores

## Ranking Algorithm

Multi-factor scoring (0.0 to 1.0):
- **Skill Match** (40%) - Overlap between user skills and opportunity requirements
- **Freshness** (15%) - How recently the opportunity was posted
- **Deadline** (15%) - Time pressure factor
- **Quality** (20%) - Featured/verified/exclusive status
- **Reward** (10%) - Compensation relative to market

## Running

```bash
# Development
cd ranker/app
PYTHONPATH=.:../../shared:../../infra python main.py

# Docker
docker build -f ranker/Dockerfile -t avasara-ranker .
docker run avasara-ranker
```

## Architecture

```
ranker/
├── app/
│   ├── main.py           # Entry point
│   ├── consumers/        # RabbitMQ consumers (rank_consumer.py)
│   ├── service/          # Ranking logic (ranking.py, ranker.py, matcher.py)
│   └── repository/       # Data access (ranking.py, opportunity.py, users_profile.py)
├── Dockerfile
└── requirements.txt
```
