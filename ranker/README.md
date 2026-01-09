# Avasara Ranker Service

Ranking and personalization service that matches opportunities to users.

## Responsibilities

- **Consume Rank Queue** - Listen to `rank.opportunity` queue
- **Match Users** - Find users whose skills match the opportunity
- **Apply Filters** - Location, deadline, preferences
- **Rank by Relevance** - Score users by match quality
- **Publish Notification Intents** - Send to `notification.intent` queue

## Does NOT

- Scrape data
- Send notifications
- Handle API requests
- Process feedback

## Matching Logic

### Skill Matching
- Extracts skills from opportunity
- Matches against user profiles
- Calculates relevance score

### Filters Applied
- Location filter (if specified)
- Deadline filter (not expired)
- User preferences (notification settings)
- Interaction history (avoid already seen)

### Ranking Algorithm
- Skill match score (0-1)
- Location match bonus
- Recency bonus
- User engagement history

## Queue Consumption

### Input
- `rank.opportunity` - New opportunities to rank

### Output
- `notification.intent` - Notification intents for matched users

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://...

# RabbitMQ
RABBITMQ_URL=amqps://...

# Geolocation
GEOAPIFY_API_KEY=...
LOCATION_FILTER_ENABLED=true
LOCATION_FILTER_MAX_DISTANCE_KM=50.0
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

1. Receive opportunity from `rank.opportunity` queue
2. Load opportunity details from database
3. Match users based on skills
4. Apply filters (location, preferences)
5. Rank users by relevance score
6. Publish notification intent for each matched user to `notification.intent` queue
