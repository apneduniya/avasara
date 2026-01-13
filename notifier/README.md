# Avasara Notifier Service

Standalone worker service that delivers notifications to users.

## Features

- Rate limiting per user
- Daily notification budget
- Multi-channel delivery (Telegram, Email)
- Queue-based notification processing

## Running

```bash
# Development
cd notifier/app
PYTHONPATH=.:../../shared:../../infra python main.py

# Docker
docker build -f notifier/Dockerfile -t avasara-notifier .
docker run avasara-notifier
```

## Architecture

```
notifier/
├── app/
│   ├── main.py           # Entry point
│   ├── consumers/        # RabbitMQ consumers
│   ├── policies/         # Rate limiting, budget
│   ├── channels/         # Telegram, Email
│   └── repository/       # Data access
├── Dockerfile
└── requirements.txt
```

## Notification Flow

1. Receive notification intent from queue
2. Check rate limit and budget
3. Load user and opportunity details
4. Build notification message
5. Publish to opportunity_notifications queue
6. Telegram bot picks up and delivers
