# Avasara Ranker Service

Standalone worker service that matches opportunities to users.

## Features

- Skill-based user matching
- Relevance scoring algorithm
- Queue-based ranking requests via RabbitMQ
- Publishes notification intents for matched users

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
│   ├── consumers/        # RabbitMQ consumers
│   ├── service/          # Matching & ranking logic
│   └── repository/       # Data access
├── Dockerfile
└── requirements.txt
```
