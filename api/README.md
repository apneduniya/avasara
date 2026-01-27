# Avasara API Service

Thin API gateway that handles HTTP requests and serves precomputed data. Never blocks on ranking computation.

## Responsibilities

- **Authentication & Authorization** - Verify user identity
- **Request Validation** - Validate incoming requests
- **Read Operations** - Serve precomputed rankings and opportunity data
- **Fallback Logic** - Intelligent fallbacks when no precomputed data exists
- **Job Enqueuing** - Publish messages to queues for async processing
- **Rate Limiting** - Protect against abuse
- **Metrics** - Expose Prometheus metrics

## Does NOT

- Scrape data
- **Compute rankings** (reads precomputed rankings only)
- Send notifications
- Process background tasks
- **Block on async operations**

## API Endpoints

### Users
- `POST /api/v1/users/onboarding` - Create user profile
- `GET /api/v1/users/profile` - Get user profile
- `PUT /api/v1/users/profile` - Update user profile (triggers ranking recompute)

### Opportunities
- `GET /api/v1/opportunities` - List opportunities (paginated)
- `GET /api/v1/opportunities/for-you` - **Personalized feed (precomputed rankings)**
- `POST /api/v1/opportunities/{id}/like` - Like opportunity (triggers ranking recompute)
- `POST /api/v1/opportunities/{id}/dislike` - Dislike opportunity (triggers ranking recompute)

### Invite Codes
- `POST /api/v1/invite-codes` - Create invite code
- `GET /api/v1/invite-codes` - List user's invite codes

### Stats
- `GET /api/v1/stats` - Get platform stats

### Status
- `GET /api/v1/status` - Health check

## Ranking Architecture

### /for-you Endpoint Behavior
1. **Read precomputed ranking** from `user_opportunity_rankings` table
2. **If ranking exists** → return immediately (< 200ms)
3. **If no ranking** → use intelligent fallback + trigger background recompute
4. **Never blocks** on ranking computation
5. **Never returns empty** - always provides opportunities

### Fallback Strategy (Multi-layered)
1. **Skill-filtered recent** opportunities (primary)
2. **Popular opportunities** based on interaction counts (secondary)
3. **Trending opportunities** based on recent creation (tertiary)

### Recompute Triggers
- **Profile updates** (skills = immediate, preferences = 5min debounce)
- **User feedback** (15min debounce)
- **Cache misses** (immediate background trigger)

## Queue Publishing

### Background Tasks
- `background.process_feedback` - Like/dislike processing
- `background.recompute_for_user` - Trigger ranking recomputation with debouncing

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
