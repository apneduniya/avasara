# Production Deployment Guide for Digital Ocean

This guide covers deploying the Avasara server and telegram-bot to Digital Ocean.

## Prerequisites

- Digital Ocean account
- Docker installed locally (for building images)
- `doctl` CLI tool installed and authenticated
- Domain name (optional, for production)
- Environment variables configured

## Architecture Overview

```
┌─────────────────┐
│  Digital Ocean  │
│   App Platform  │
├─────────────────┤
│                 │
│  ┌───────────┐  │
│  │  Server   │  │  Port 8000
│  │ Container │  │  PYTHONPATH="/app:/shared"
│  └───────────┘  │
│                 │
│  ┌───────────┐  │
│  │Telegram   │  │  Background
│  │Bot        │  │  Service
│  │Container  │  │  PYTHONPATH="/app:/shared"
│  └───────────┘  │
│                 │
│  ┌───────────┐  │
│  │ PostgreSQL│  │  Managed DB
│  │ Database  │  │
│  └───────────┘  │
│                 │
│  ┌───────────┐  │
│  │  Redis    │  │  Managed Cache
│  └───────────┘  │
│                 │
│  ┌───────────┐  │
│  │ RabbitMQ  │  │  Message Queue
│  └───────────┘  │
└─────────────────┘
```

### Container Structure

Both containers have the following structure:
- `/app/app/` - Application code (for `from app.*` imports)
- `/shared/` - Shared package (for `from shared.*` imports)
- `PYTHONPATH="/app:/shared"` - Configured in Dockerfiles

The telegram-bot automatically detects Docker environment and skips local path manipulation, relying on `PYTHONPATH` instead.

## Step 0: Test Docker Images Locally (Recommended)

Before deploying to production, test your Docker images locally:

### Using Docker Compose

**Note**: The docker-compose.yml only includes the two application services. You'll need to provide external database, Redis, and RabbitMQ services.

1. Create a `.env` file from `.env.example`:
```bash
cp .env.example .env
# Edit .env with your actual credentials
```

2. Start the services:
```bash
# From workspace root
docker-compose up -d

# Check logs
docker-compose logs -f server
docker-compose logs -f telegram-bot

# Test server health
curl http://localhost:8000/status

# Stop services
docker-compose down
```

### Test Individual Images

```bash
# Test server image
docker run -d \
  -p 8000:8000 \
  -e DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db \
  -e REDIS_URL=redis://host:6379/0 \
  avasara-server:latest

# Test telegram-bot image
docker run -d \
  -e DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db \
  -e TELEGRAM_BOT_TOKEN=your_token \
  avasara-telegram-bot:latest
```

## Step 1: Build Docker Images

**Important**: Both Dockerfiles expect the build context to be the **workspace root**, not the individual service directories. This is necessary to include the `shared/` package.

### Option A: Using the Build Script (Recommended)

From the workspace root:

```bash
# Build both images
./build-docker.sh all

# Or build individually
./build-docker.sh server
./build-docker.sh telegram-bot
```

### Option B: Manual Build Commands

From the workspace root:

```bash
# Build server image
docker build -t avasara-server:latest -f server/Dockerfile .

# Build telegram-bot image
docker build -t avasara-telegram-bot:latest -f telegram-bot/Dockerfile .
```

**Note**: Always run these commands from the workspace root (`/avasara/`), not from within `server/` or `telegram-bot/` directories.

### Tag Images for Digital Ocean Container Registry

```bash
# Replace YOUR_REGISTRY with your DO registry name (e.g., registry.digitalocean.com/avasara)
docker tag avasara-server:latest registry.digitalocean.com/avasara/avasara-server:latest
docker tag avasara-telegram-bot:latest registry.digitalocean.com/avasara/avasara-telegram-bot:latest
```

## Step 2: Push Images to Digital Ocean Container Registry

### Create Registry (if not exists)

```bash
doctl registry create avasara
```

### Login to Registry

```bash
doctl registry login
```

### Push Images

```bash
docker push registry.digitalocean.com/avasara/avasara-server:latest
docker push registry.digitalocean.com/avasara/avasara-telegram-bot:latest
```

## Step 3: Set Up Digital Ocean Resources

### 3.1 Create Managed PostgreSQL Database

1. Go to Digital Ocean Dashboard → Databases
2. Create a new PostgreSQL database
3. Note the connection string
4. Create a database user and password
5. **Important**: Whitelist your App Platform resources

### 3.2 Create Managed Redis (if needed)

1. Go to Digital Ocean Dashboard → Databases
2. Create a new Redis database
3. Note the connection details

### 3.3 Set Up RabbitMQ

**Option A: Managed RabbitMQ Service**
- Use a managed service like CloudAMQP or AWS MQ
- Update `RABBITMQ_URL` in environment variables

**Option B: Self-hosted RabbitMQ Container**
- Deploy RabbitMQ as a separate app on App Platform
- Use the internal service URL

## Step 4: Deploy Using Digital Ocean App Platform

### 4.1 Create App Specification File

Create `app.yaml` in your repository root:

```yaml
name: avasara
region: nyc

services:
  - name: server
    github:
      repo: your-username/avasara
      branch: main
      deploy_on_push: true
    dockerfile_path: server/Dockerfile
    dockerfile_context: .
    source_dir: server
    build_command: docker build -t avasara-server -f server/Dockerfile .
    run_command: uvicorn app.main:create_application --host 0.0.0.0 --port 8000 --factory
    environment_slug: python
    instance_count: 2
    instance_size_slug: basic-xxs
    http_port: 8000
    routes:
      - path: /
    health_check:
      http_path: /status
    envs:
      - key: ENVIRONMENT
        value: production
      - key: DATABASE_URL
        value: ${db.DATABASE_URL}
        scope: RUN_TIME
        type: SECRET
      - key: REDIS_URL
        value: ${redis.REDIS_URL}
        scope: RUN_TIME
        type: SECRET
      - key: RABBITMQ_URL
        value: ${rabbitmq.RABBITMQ_URL}
        scope: RUN_TIME
        type: SECRET
      - key: SENTRY_DSN
        value: ${SENTRY_DSN}
        scope: RUN_TIME
        type: SECRET
      - key: WORKER_ID
        value: "0"
        scope: RUN_TIME
      - key: APSCHEDULER_ENABLED
        value: "true"
        scope: RUN_TIME
      - key: APSCHEDULER_WORKER_ID
        value: "0"
        scope: RUN_TIME
    databases:
      - name: db
        engine: PG
        production: true
    redis:
      - name: redis
        production: true

  - name: telegram-bot
    github:
      repo: your-username/avasara
      branch: main
      deploy_on_push: true
    dockerfile_path: telegram-bot/Dockerfile
    dockerfile_context: .
    source_dir: telegram-bot
    build_command: docker build -t avasara-telegram-bot -f telegram-bot/Dockerfile .
    run_command: python -m app.main
    environment_slug: python
    instance_count: 1
    instance_size_slug: basic-xxs
    envs:
      - key: ENVIRONMENT
        value: production
      - key: DATABASE_URL
        value: ${db.DATABASE_URL}
        scope: RUN_TIME
        type: SECRET
      - key: RABBITMQ_URL
        value: ${rabbitmq.RABBITMQ_URL}
        scope: RUN_TIME
        type: SECRET
      - key: TELEGRAM_BOT_TOKEN
        value: ${TELEGRAM_BOT_TOKEN}
        scope: RUN_TIME
        type: SECRET
    databases:
      - name: db
        engine: PG
        production: true

workers:
  - name: scheduler-worker
    github:
      repo: your-username/avasara
      branch: main
      deploy_on_push: true
    dockerfile_path: server/Dockerfile
    dockerfile_context: .
    source_dir: server
    build_command: docker build -t avasara-server -f server/Dockerfile .
    run_command: uvicorn app.main:create_application --host 0.0.0.0 --port 8000 --factory
    environment_slug: python
    instance_count: 1
    instance_size_slug: basic-xxs
    envs:
      - key: ENVIRONMENT
        value: production
      - key: DATABASE_URL
        value: ${db.DATABASE_URL}
        scope: RUN_TIME
        type: SECRET
      - key: WORKER_ID
        value: "1"
        scope: RUN_TIME
      - key: APSCHEDULER_ENABLED
        value: "true"
        scope: RUN_TIME
      - key: APSCHEDULER_WORKER_ID
        value: "1"
        scope: RUN_TIME
    databases:
      - name: db
        engine: PG
        production: true
```

### 4.2 Deploy via CLI

```bash
# Install doctl if not already installed
# brew install doctl (macOS) or see: https://docs.digitalocean.com/reference/doctl/how-to/install/

# Authenticate
doctl auth init

# Create the app
doctl apps create --spec app.yaml
```

### 4.3 Deploy via Web UI

1. Go to Digital Ocean Dashboard → App Platform
2. Click "Create App"
3. Connect your GitHub repository
4. Configure services manually or upload `app.yaml`
5. Set environment variables
6. Deploy

## Step 5: Configure Environment Variables

Set these in Digital Ocean App Platform:

**Note**: `PYTHONPATH` is automatically set to `/app:/shared` in the Dockerfiles, so you don't need to configure it manually.

### Server Environment Variables

```bash
ENVIRONMENT=production
LOG_LEVEL=INFO
DATABASE_URL=<from managed database>
REDIS_URL=<from managed redis>
RABBITMQ_URL=<your rabbitmq url>
SENTRY_DSN=<your sentry dsn>
SENTRY_ENABLED=true
WORKER_ID=0
APSCHEDULER_ENABLED=true
APSCHEDULER_WORKER_ID=0
# Add all other required config from app/config/settings.py
```

### Telegram Bot Environment Variables

```bash
ENVIRONMENT=production
LOG_LEVEL=INFO
DATABASE_URL=<from managed database>
RABBITMQ_URL=<your rabbitmq url>
TELEGRAM_BOT_TOKEN=<your bot token>
# Add all other required config
```

**Note**: The telegram-bot automatically detects the Docker environment (via `PYTHONPATH` containing `/shared`) and skips local path manipulation, ensuring imports work correctly.

## Step 6: Database Migrations

Run Alembic migrations after deployment:

```bash
# SSH into the server container or use doctl
doctl apps exec <app-id> --component server -- alembic upgrade head
```

Or create a one-time migration job in App Platform.

**Note**: Alembic is located at `/app/alembic/` in the container, so the command should work from the `/app` directory.

## Step 7: Set Up Monitoring & Logging

### 7.1 Sentry Integration

- Already configured in code
- Ensure `SENTRY_DSN` is set in environment variables

### 7.2 Digital Ocean Monitoring

- Enable monitoring in App Platform dashboard
- Set up alerts for:
  - High CPU usage
  - High memory usage
  - Failed health checks
  - High error rates

### 7.3 Log Aggregation

- Use Digital Ocean's built-in log aggregation
- Or integrate with external services (Datadog, Logtail, etc.)

## Step 8: Set Up CI/CD (Optional but Recommended)

### GitHub Actions Workflow

Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy to Digital Ocean

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Install doctl
        uses: digitalocean/action-doctl@v2
        with:
          token: ${{ secrets.DIGITALOCEAN_ACCESS_TOKEN }}
      
      - name: Build and push Docker images
        run: |
          # Build and push logic here
      
      - name: Deploy to App Platform
        run: |
          doctl apps create-deployment <app-id>
```

## Step 9: Post-Deployment Checklist

- [ ] Verify server health endpoint: `https://your-domain.com/status`
- [ ] Check database connectivity
- [ ] Verify RabbitMQ connection
- [ ] Test Telegram bot functionality
- [ ] Verify scheduler is running (check logs)
- [ ] **Verify imports work correctly** (see below)
- [ ] Set up SSL/TLS (automatic with App Platform)
- [ ] Configure custom domain (if applicable)
- [ ] Set up backup strategy for database
- [ ] Configure log retention
- [ ] Set up monitoring alerts
- [ ] Document deployment process

### Verifying Imports Work Correctly

To verify that both `app.*` and `shared.*` imports work in production:

```bash
# Test server imports
doctl apps exec <app-id> --component server -- python -c "from app.main import create_application; from shared.messages.types import Message; print('✅ Server imports work!')"

# Test telegram-bot imports
doctl apps exec <app-id> --component telegram-bot -- python -c "from app.main import main; from shared.messages.types import Message; print('✅ Telegram bot imports work!')"

# Check PYTHONPATH
doctl apps exec <app-id> --component server -- python -c "import os; print('PYTHONPATH:', os.environ.get('PYTHONPATH', 'Not set'))"
```

Expected output should show `PYTHONPATH: /app:/shared` and both import tests should succeed.

## Step 10: Scaling Considerations

### Horizontal Scaling

- **Server**: Scale based on traffic (2-4 instances recommended)
- **Telegram Bot**: Usually 1 instance is sufficient
- **Scheduler Worker**: 1 instance (only one should run)

### Vertical Scaling

- Start with `basic-xxs` (512MB RAM)
- Monitor and upgrade to `basic-xs` (1GB) or higher if needed
- Consider `professional-xs` for production workloads

### Database Scaling

- Start with basic managed database
- Upgrade as data grows
- Enable read replicas if needed

## Troubleshooting

### Common Issues

1. **Container fails to start**
   - Check logs: `doctl apps logs <app-id> --component server`
   - Verify environment variables
   - Check database connectivity

2. **Import errors for shared package**
   - Verify `PYTHONPATH` includes `/shared` (should be `PYTHONPATH="/app:/shared"`)
   - Check Dockerfile COPY commands - shared should be copied to `/shared`
   - Verify both `from app.*` and `from shared.*` imports work
   - In Docker: `PYTHONPATH` is automatically set, path manipulation in code is skipped

3. **Database connection errors**
   - Verify database is whitelisted for App Platform
   - Check connection string format
   - Verify credentials

4. **RabbitMQ connection issues**
   - Verify `RABBITMQ_URL` is correct
   - Check network connectivity
   - Verify credentials

### Useful Commands

```bash
# View logs
doctl apps logs <app-id> --component server --follow

# Execute commands in container
doctl apps exec <app-id> --component server -- <command>

# View app details
doctl apps get <app-id>

# Update environment variables
doctl apps update <app-id> --spec app.yaml
```

## Security Best Practices

1. **Never commit secrets** - Use App Platform secrets
2. **Use non-root user** - Already configured in Dockerfiles
3. **Enable firewall** - Configure in Digital Ocean
4. **Regular updates** - Keep base images updated
5. **Monitor access** - Review logs regularly
6. **Backup strategy** - Automated database backups

## Cost Estimation

- **App Platform**: ~$12-24/month (2 services, basic tier)
- **Managed PostgreSQL**: ~$15/month (basic)
- **Managed Redis**: ~$15/month (optional)
- **RabbitMQ**: ~$0-20/month (self-hosted or managed)
- **Total**: ~$42-74/month

## Next Steps

1. Set up staging environment
2. Implement blue-green deployments
3. Set up automated backups
4. Configure CDN (if needed)
5. Set up API rate limiting
6. Implement caching strategy
7. Set up performance monitoring

## Support

For issues or questions:
- Digital Ocean Docs: https://docs.digitalocean.com/products/app-platform/
- Digital Ocean Community: https://www.digitalocean.com/community
