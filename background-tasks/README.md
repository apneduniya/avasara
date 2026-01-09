# Avasara Background Tasks Service

Async side-effects processor for feedback and recompute operations.

## Responsibilities

- **Process Feedback** - Save like/dislike interactions
- **Recompute For You Feed** - Regenerate personalized feed
- **Update User Preferences** - Learn from user behavior

## Does NOT

- Scrape data
- Rank opportunities
- Send notifications
- Handle API requests

## Queue Consumption

### Input
- `background.process_feedback` - Like/dislike feedback
- `background.recompute_for_user` - Trigger feed recompute

### Output
- None (updates database and cache)

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://...

# RabbitMQ
RABBITMQ_URL=amqps://...

# Redis
REDIS_URL=redis://...
```

## Running

```bash
pip install -r requirements.txt
pip install -e ../shared
pip install -e ../infra
cd app
python main.py
```

## Flow

### Feedback Processing
1. Receive feedback from `background.process_feedback` queue
2. Save interaction to database
3. Update user preferences based on feedback

### Recompute Processing
1. Receive recompute request from `background.recompute_for_user` queue
2. Regenerate personalized feed for user
3. Update Redis cache
