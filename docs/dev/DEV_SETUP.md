# Avasara Development Setup

## Quick Start

1. **Add local domain to /etc/hosts:**
```bash
echo "127.0.0.1 api.avasara.local" | sudo tee -a /etc/hosts
```

2. **Start services:**
```bash
docker-compose -f docker-compose.dev.yml up -d
```

3. **Access services:**
- API: http://api.avasara.local
- Traefik Dashboard: http://localhost:8080

## Features

✅ **Hot Reload** - Code changes are picked up automatically via volume mounts
✅ **Local Domain** - Access API via `api.avasara.local` 
✅ **Debug Logging** - LOG_LEVEL set to DEBUG
✅ **Traefik Dashboard** - Monitor routes at http://localhost:8080

## Development Workflow

### Making Changes
1. Edit code in `api/app/`, `scraper/app/`, etc.
2. Changes are automatically reflected (Python reloads on file change)
3. For dependency changes, rebuild: `docker-compose -f docker-compose.dev.yml build <service>`

### View Logs
```bash
# All services
docker-compose -f docker-compose.dev.yml logs -f

# Specific service
docker-compose -f docker-compose.dev.yml logs -f api
```

### Restart Service
```bash
docker-compose -f docker-compose.dev.yml restart api
```

### Stop All
```bash
docker-compose -f docker-compose.dev.yml down
```

## Volume Mounts

All services mount their code directories with `:cached` for better performance:
- `./api/app:/app:cached`
- `./scraper/app:/app:cached`
- `./ranker/app:/app:cached`
- `./notifier/app:/app:cached`
- `./background-tasks/app:/app:cached`
- `./telegram-bot/app:/app:cached`

Shared code is mounted as read-only:
- `./shared:/shared:ro`
- `./infra:/infra:ro`

## Environment Variables

Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
```

Required variables:
- `DATABASE_URL`
- `RABBITMQ_URL`
- `REDIS_URL`
- `OPENAI_API_KEY`
- `TELEGRAM_BOT_TOKEN`

## Troubleshooting

### Port conflicts
If port 80 or 8080 is in use:
```bash
# Check what's using the port
lsof -i :80
lsof -i :8080
```

### Service not starting
```bash
# Check logs
docker-compose -f docker-compose.dev.yml logs <service>

# Rebuild
docker-compose -f docker-compose.dev.yml build --no-cache <service>
```

### Clear everything and restart
```bash
docker-compose -f docker-compose.dev.yml down -v
docker-compose -f docker-compose.dev.yml up -d --build
```
