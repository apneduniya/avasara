# Avasara Notifier Service

Notification decision engine that applies policies and rate limiting.

## Responsibilities

- **Consume Notification Intents** - Listen to `notification.intent` queue
- **Apply Notification Policies** - Check user preferences, frequency
- **Rate Limiting** - Max 10 notifications per hour per user
- **Deduplication** - Avoid duplicate notifications
- **Publish to Delivery Queue** - Send to `opportunity_notifications`

## Does NOT

- Scrape data
- Rank opportunities
- Send actual notifications (that's telegram-bot's job)
- Handle API requests

## Policies Applied

### User Preferences
- Check if notifications are paused
- Respect notification frequency (realtime/daily/weekly)
- Check delivery channel (telegram username)

### Rate Limiting
- Max 10 notifications per hour per user
- Uses Redis for tracking

### Deduplication
- Check if user already interacted with opportunity
- Avoid sending duplicate notifications

## Queue Consumption

### Input
- `notification.intent` - Notification intents from ranker

### Output
- `opportunity_notifications` - Approved notifications for delivery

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

1. Receive notification intent from `notification.intent` queue
2. Load user profile
3. Check if notifications are paused
4. Check notification frequency settings
5. Check if user already interacted with opportunity
6. Apply rate limiting (max 10/hour)
7. Build notification message
8. Publish to `opportunity_notifications` queue for delivery
