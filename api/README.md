# Avasara API Service

Thin API gateway that handles HTTP requests and enqueues jobs to other services.

## Responsibilities

- **Authentication & Authorization** - Verify user identity
- **Request Validation** - Validate incoming requests
- **Read Operations** - Query database for data
- **Job Enqueuing** - Publish messages to queues for async processing
- **Rate Limiting** - Protect against abuse
- **Metrics** - Expose Prometheus metrics

## Does NOT

- Scrape data
- Rank opportunities
- Send notifications
- Process background tasks

## API Endpoints

### Users
- `POST /api/v1/users/onboarding` - Create user profile
- `GET /api/v1/users/profile` - Get user profile
- `PUT /api/v1/users/profile` - Update user profile

### Opportunities
- `GET /api/v1/opportunities` - List opportunities (paginated)
- `POST /api/v1/opportunities/{id}/like` - Like opportunity
- `POST /api/v1/opportunities/{id}/dislike` - Dislike opportunity

### Invite Codes
- `POST /api/v1/invite-codes` - Create invite code
- `GET /api/v1/invite-codes` - List user's invite codes

### Stats
- `GET /api/v1/stats` - Get platform stats

### Status
- `GET /api/v1/status` - Health check

## Queue Publishing

### Background Tasks
- `background.process_feedback` - Like/dislike processing
- `background.recompute_for_user` - Trigger re-ranking for user

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://...
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=avasara

# RabbitMQ
RABBITMQ_URL=amqps://...
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USERNAME=guest
RABBITMQ_PASSWORD=guest

# Redis (optional)
REDIS_URL=redis://...

# Auth
JWT_SECRET=...
FRONTEND_URL=http://localhost:3000

# Rate Limiting
RATE_LIMIT_ENABLED=true

# Metrics
METRICS_ENABLED=true
```

## Running Locally

```bash
# Install dependencies
pip install -r requirements.txt
pip install -e ../shared
pip install -e ../infra

# Set environment variables
export DATABASE_URL="postgresql+asyncpg://..."
export RABBITMQ_URL="amqps://..."

# Run
cd app
python main.py
```

## Docker

```bash
# Build
docker build -t avasara-api -f api/Dockerfile .

# Run
docker run -p 8000:8000 --env-file .env avasara-api
```

## Architecture

```
Client Request
     ↓
API Gateway (this service)
     ↓
├─→ Database (read operations)
└─→ RabbitMQ (write operations)
         ↓
    Other Services
```

## Service Communication

- **Synchronous**: Client ← HTTP → API
- **Asynchronous**: API → Queue → Services
