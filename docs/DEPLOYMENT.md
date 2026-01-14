# Production Deployment Guide

This guide covers deploying Avasara's microservices architecture to Digital Ocean using App Platform and managed services.

## Architecture Overview

Avasara is deployed as a suite of microservices:
- **API (`api/`)**: Public HTTP endpoints for web/mobile clients.
- **Telegram Bot (`telegram-bot/`)**: Long-polling bot for user interaction.
- **Scraper (`scraper/`)**: Background worker for fetching opportunities.
- **Ranker (`ranker/`)**: Matches opportunities to users and calculates scores.
- **Notifier (`notifier/`)**: Delivers alerts across multiple channels.
- **Background Tasks (`background-tasks/`)**: Handles async cleanup and maintenance.

### Infrastructure Components
- **Managed PostgreSQL**: Primary data store.
- **Managed Redis**: Caching and rate limiting.
- **RabbitMQ**: Event-driven communication between services.

---

## Deployment via Digital Ocean App Platform

### Service Configuration (`app.yaml`)

Each service should be defined in your `app.yaml`. Below is the logical mapping for the core services:

```yaml
services:
  - name: api
    dockerfile_path: api/Dockerfile
    http_port: 8000
    envs:
      - key: PYTHONPATH
        value: "/app:/shared:/infra"

  - name: scraper
    dockerfile_path: scraper/Dockerfile
    run_command: python -m app.main
    envs:
      - key: APSCHEDULER_ENABLED
        value: "true"

  - name: ranker
    dockerfile_path: ranker/Dockerfile

  - name: notifier
    dockerfile_path: notifier/Dockerfile

  - name: telegram-bot
    dockerfile_path: telegram-bot/Dockerfile
```

### Shared Context
All Docker builds must use the **workspace root** as the context to allow access to the `/shared` and `/infra` directories.

---

## Deployment Steps

1. **Build & Push Images**:
   Use the root `build-docker.sh` to build all images locally for testing:
   ```bash
   ./build-docker.sh all
   ```

2. **Database Migrations**:
   Run Alembic migrations from the API or Background Tasks container:
   ```bash
   alembic upgrade head
   ```

3. **Environment Variables**:
   Ensure all services have access to:
   - `DATABASE_URL` / `ASYNC_DATABASE_URL`
   - `REDIS_URL`
   - `RABBITMQ_URL`
   - `SENTRY_DSN` (for observability)

---

## Scaling Strategy

- **API**: Scale horizontally (2-4 instances) based on traffic.
- **Workers (Scraper, Ranker, Notifier)**: Usually 1-2 instances are sufficient.
- **Telegram Bot**: 1 instance (aiogram long-polling limitation).

---

## Monitoring & Health Checks

- **Health Endpoint**: `GET /api/status` or `GET /api/health`
- **Error Tracking**: Integrated with Sentry.
- **Metrics**: Exposed via Prometheus at `:9090` for Grafana dashboards.
