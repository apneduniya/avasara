# Background Tasks Service

Asynchronous background worker that processes user feedback and triggers personalized opportunity ranking recomputation with intelligent debouncing.

## Responsibilities

1. **Feedback Processing** - Consumes `background.process_feedback` queue to persist user interactions (likes/dislikes/views)
2. **Ranking Triggers** - Consumes `background.recompute_for_user` queue and triggers ranking recomputation with debouncing

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Background Tasks Service                   │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────────┐         ┌─────────────────────────┐    │
│  │ FeedbackConsumer│         │  RecomputeConsumer      │    │
│  │                 │         │                         │    │
│  │ Queue:          │         │ Queue:                  │    │
│  │ background.     │         │ background.             │    │
│  │ process_feedback│         │ recompute_for_user      │    │
│  └────────┬────────┘         └───────────┬─────────────┘    │
│           │                              │                   │
│           ▼                              ▼                   │
│  ┌─────────────────┐         ┌─────────────────────────┐    │
│  │ InteractionRepo │         │ RankingTriggerService   │    │
│  │                 │         │                         │    │
│  │ - save_interact │         │ - debouncing logic      │    │
│  │ - track_view    │         │ - priority handling     │    │
│  └────────┬────────┘         │ - rank opportunities    │    │
│           │                  │ - cache result          │    │
│           ▼                  └───────────┬─────────────┘    │
│     ┌──────────┐                         │                   │
│     │ Postgres │◄────────────────────────┘                   │
│     └──────────┘                         │                   │
│                                          ▼                   │
│                                    ┌──────────┐              │
│                                    │  Redis   │              │
│                                    └──────────┘              │
└─────────────────────────────────────────────────────────────┘
```

## Queue Payloads

### ProcessFeedbackPayload
```json
{
  "user_id": "user_123",
  "opportunity_id": 456,
  "interaction_type": "like|dislike|view",
  "dislike_reason": "not_relevant",
  "dislike_feedback_text": "Optional free text",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### RecomputeForUserPayload
```json
{
  "user_id": "user_123",
  "reason": "profile_update|feedback_threshold|manual",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

## Running Locally

```bash
# From repository root
docker-compose up background-tasks
```

## Environment Variables

- `DATABASE_URL` - PostgreSQL connection string
- `RABBITMQ_URL` - RabbitMQ connection string
- `REDIS_URL` - Redis connection string
