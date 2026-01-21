# Avasara Architecture Guide

> A comprehensive architecture document for refactoring the Avasara codebase into a clean, scalable microservices architecture.

## 📋 Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [High-Level System Design](#high-level-system-design)
3. [Proposed Directory Structure](#proposed-directory-structure)
4. [Service Breakdown](#service-breakdown)
5. [Shared Module Design](#shared-module-design)
6. [Infrastructure Layer](#infrastructure-layer)
7. [Communication Patterns](#communication-patterns)
8. [Data Flow](#data-flow)
9. [Layered Architecture (Per Service)](#layered-architecture-per-service)
10. [Migration Strategy](#migration-strategy)
11. [Lessons & Best Practices](#lessons--best-practices)

---

## Architecture Overview

The refactored Avasara architecture follows a **microservices pattern with shared kernel** approach, separating concerns into distinct, independently deployable services while maintaining a shared library for common models, schemas, and infrastructure.

### Core Principles

1. **Single Responsibility**: Each service handles one domain concern
2. **Shared Nothing (except kernel)**: Services don't share databases or state directly
3. **Event-Driven Communication**: Services communicate via message queues (RabbitMQ)
4. **Infrastructure as Code**: All infrastructure adapters live in a centralized `infra/` module
5. **Domain-Driven Design**: Clear separation between domain logic, infrastructure, and presentation

---

## High-Level System Design

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              EXTERNAL CLIENTS                                │
│                    (Web App, Mobile App, Telegram Bot)                       │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                             REVERSE PROXY                                    │
│                            (Traefik/Nginx)                                   │
│                    - TLS Termination                                         │
│                    - Rate Limiting                                           │
│                    - Load Balancing                                          │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
              ┌───────────────────────┴───────────────────────┐
              ▼                                               ▼
┌──────────────────────────┐                   ┌──────────────────────────┐
│        API SERVICE       │                   │     TELEGRAM BOT         │
│    (Public HTTP API)     │                   │   (Long Polling/Webhook) │
│   ─────────────────────  │                   │   ─────────────────────  │
│   • User Authentication  │                   │   • User Notifications   │
│   • Profile Management   │                   │   • Interactive Commands │
│   • Opportunity Queries  │                   │   • Onboarding Flow      │
│   • Stats & Status       │                   │                          │
└──────────────────────────┘                   └──────────────────────────┘
              │                                               │
              └───────────────────────┬───────────────────────┘
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           MESSAGE BROKER                                     │
│                            (RabbitMQ)                                        │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐     │
│   │ scrape.resource │  │ rank.opportunity│  │ notification.intent     │     │
│   │                 │  │                 │  │ background.recompute    │     │
│   └─────────────────┘  └─────────────────┘  └─────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────────────┘
              │                       │                       │
              ▼                       ▼                       ▼
┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
│   SCRAPER SERVICE    │  │    RANKER SERVICE    │  │   NOTIFIER SERVICE   │
│   ─────────────────  │  │   ─────────────────  │  │   ─────────────────  │
│   • Platform Scrapers│  │   • Ranking Compute  │  │   • Notification     │
│   • Data Extraction  │  │   • Score Persistence│  │     Policies         │
│   • Scheduling       │  │   • User Matching    │  │   • Budget Control   │
│   • LLM Processing   │  │   • Notification     │  │   • Multi-Channel    │
│   • Rank Triggers    │  │     Intent Emission  │  │     Delivery         │
└──────────────────────┘  └──────────────────────┘  └──────────────────────┘
              │                       │                       │
              └───────────────────────┴───────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          DATA STORES                                         │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐     │
│   │   PostgreSQL    │  │      Redis      │  │   Object Storage (S3)  │     │
│   │   (Primary DB)  │  │ (Cache/Debounce)│  │   (Assets/Uploads)     │     │
│   │ + Ranking Tables│  │                 │  │                        │     │
│   └─────────────────┘  └─────────────────┘  └─────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Proposed Directory Structure

```
avasara/
├── .github/                    # GitHub Actions, workflows
├── docs/                       # Documentation
│   ├── DEPLOYMENT.md
│   ├── MONITORING_SETUP.md
│   └── PERSONALIZATION_SYSTEM.md
│
├── infra/                      # 🔧 INFRASTRUCTURE ADAPTERS (Shared across services)
│   ├── __init__.py
│   ├── pyproject.toml
│   ├── postgres/               # PostgreSQL connection management
│   │   ├── __init__.py
│   │   ├── config.py           # Database configuration
│   │   └── session.py          # Async session factory, connection pooling
│   ├── rabbitmq/               # RabbitMQ client
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── client.py           # Publisher/Consumer implementation
│   └── redis_adapter/          # Redis client
│       ├── __init__.py
│       └── client.py
│
├── shared/                     # 📦 SHARED KERNEL (Domain contracts)
│   ├── __init__.py
│   ├── pyproject.toml
│   ├── models/                 # SQLAlchemy ORM models (source of truth)
│   │   ├── __init__.py
│   │   ├── base.py             # BaseOrm, BaseSchema
│   │   ├── opportunity.py
│   │   ├── users_profile.py
│   │   ├── user_opportunity_interaction.py
│   │   └── invite_code.py
│   ├── schemas/                # Pydantic DTOs
│   │   ├── opportunity.py
│   │   ├── users_profile.py
│   │   ├── llm.py
│   │   └── status.py
│   ├── events/                 # Queue/Event name constants
│   │   └── __init__.py         # SCRAPE_RESOURCE_HUB, RANK_OPPORTUNITY, etc.
│   ├── queues/                 # Queue message payloads (Pydantic models)
│   │   └── __init__.py         # ScrapePayload, RankPayload, NotificationPayload
│   └── messages/               # Telegram/Notification message templates
│       ├── __init__.py
│       ├── types.py
│       ├── onboarding.py
│       ├── guidance.py
│       └── renderers/
│
├── api/                        # 🌐 API SERVICE (HTTP endpoints only)
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── main.py
│   └── app/
│       ├── __init__.py
│       ├── main.py             # FastAPI app factory
│       ├── config/
│       │   ├── settings.py     # Environment configuration
│       │   └── exception_config.py
│       ├── core/               # Cross-cutting concerns
│       │   ├── auth.py         # Authentication
│       │   ├── logging.py
│       │   ├── middleware.py   # RequestID, etc.
│       │   ├── rate_limit.py
│       │   └── metrics.py
│       ├── controllers/        # Route handlers (thin layer)
│       │   ├── opportunity.py
│       │   ├── users_profile.py
│       │   ├── invite_code.py
│       │   ├── stats.py
│       │   └── status.py
│       ├── service/            # Business logic
│       │   ├── opportunity/
│       │   │   ├── data.py
│       │   │   ├── cache.py
│       │   │   └── filter/
│       │   ├── users/
│       │   └── auth/
│       ├── repository/         # Data access layer
│       │   ├── core/
│       │   │   ├── repository.py  # BaseRepository
│       │   │   └── session.py     # DB session dependency
│       │   ├── opportunity.py
│       │   └── users_profile.py
│       ├── helpers/            # Utility functions
│       ├── utils/              # General utilities
│       └── static/             # Static constants
│
├── scraper/                    # 🕷️ SCRAPER SERVICE (Background worker)
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── main.py             # Entry point (asyncio event loop)
│       ├── config/
│       │   └── settings.py
│       ├── core/
│       │   └── logging.py
│       ├── consumers/          # Queue consumers
│       │   └── scrape_consumer.py
│       ├── scheduler/          # APScheduler jobs
│       │   ├── manager.py
│       │   └── resource_hub_scheduler.py
│       ├── platforms/          # Platform-specific scrapers
│       │   ├── __init__.py
│       │   ├── superteam/
│       │   │   ├── routes.py
│       │   │   └── superteam_bounty_listing.py
│       │   ├── luma/
│       │   │   └── luma_calendar.py
│       │   ├── karma/
│       │   │   └── karma_grants.py
│       │   └── twitter.py
│       ├── agent/              # LLM-based extraction
│       │   └── extractor.py
│       ├── service/            # Scraper business logic
│       ├── repository/         # Data access
│       ├── helpers/
│       └── utils/
│
├── ranker/                     # 📊 RANKER SERVICE (Matching & Scoring)
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── main.py             # Entry point
│       ├── config/
│       ├── core/
│       ├── consumers/          # Queue consumers
│       │   └── rank_consumer.py
│       ├── matcher.py          # User-Opportunity matching logic
│       ├── ranker.py           # Relevance scoring
│       ├── filters/            # Pre-ranking filters
│       │   ├── skill_filter.py
│       │   └── location_filter.py
│       ├── service/
│       │   ├── opportunity/
│       │   └── users/
│       ├── repository/
│       ├── helpers/
│       └── utils/
│
├── notifier/                   # 📬 NOTIFIER SERVICE (Notification delivery)
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── main.py
│       ├── config/
│       ├── core/
│       ├── consumers/          # Queue consumers
│       │   └── notification_consumer.py
│       ├── policies/           # Notification rules
│       │   ├── frequency.py    # Rate limiting per user
│       │   └── budget.py       # Daily notification budget
│       ├── channels/           # Delivery channels
│       │   ├── telegram.py
│       │   ├── email.py
│       │   └── push.py
│       ├── repository/
│       └── utils/
│
├── server/                     # 🖥️ MONOLITH/HYBRID SERVER (Legacy support)
│   ├── Dockerfile              # Can run API + Scheduler in same container
│   ├── pyproject.toml
│   ├── alembic/                # Database migrations
│   │   ├── versions/
│   │   └── env.py
│   ├── alembic.ini
│   └── app/
│       ├── main.py             # Includes scheduler if WORKER_ID matches
│       ├── config/
│       ├── controllers/
│       ├── service/
│       │   └── scheduler/      # APScheduler (if not using separate scraper)
│       ├── repository/
│       └── ...
│
├── telegram-bot/               # 🤖 TELEGRAM BOT SERVICE
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── app/
│       ├── main.py
│       ├── handlers/           # Command handlers
│       ├── consumers/          # RabbitMQ consumers for notifications
│       └── utils/
│
├── platform/                   # 🖼️ FRONTEND (Next.js)
│   ├── package.json
│   ├── app/                    # Next.js app router
│   ├── components/
│   ├── lib/
│   ├── hooks/
│   ├── services/               # API client services
│   ├── types/
│   └── utils/
│
├── grafana/                    # 📈 Monitoring dashboards
│   ├── provisioning/
│   └── dashboards/
│
├── docker-compose.yml          # Development/Production orchestration
├── docker-compose.dev.yml      # Development overrides
├── prometheus.yml              # Prometheus scrape config
├── traefik.toml                # Reverse proxy config
├── pyproject.toml              # Root project (workspace coordination)
└── README.md
```

---

## Service Breakdown

### 1. API Service (`api/`)

**Purpose**: Handles all HTTP requests from clients. Stateless, horizontally scalable.

**Responsibilities**:
- User authentication & authorization
- Profile CRUD operations
- Opportunity queries (with caching)
- Stats & health endpoints
- Publishes events to RabbitMQ for async processing

**Does NOT**:
- Run schedulers
- Perform scraping
- Execute ranking logic (deferred to Ranker service)

**Key Patterns**:
```
Controller → Service → Repository → Database
         ↘ RabbitMQ Publisher (for async tasks)
```

### 2. Scraper Service (`scraper/`)

**Purpose**: Fetches opportunities from external platforms.

**Responsibilities**:
- Scheduled scraping jobs (APScheduler)
- Platform-specific adapters (Superteam, Luma, Karma, etc.)
- LLM-based data extraction
- Publishes `rank.opportunity` events after scraping

**Communication**:
- Consumes: `scrape.resource_hub`
- Publishes: `rank.opportunity`

### 3. Ranker Service (`ranker/`)

**Purpose**: Matches opportunities to users and computes relevance scores.

**Responsibilities**:
- User-opportunity matching
- Skill-based filtering
- Location-based filtering
- Relevance scoring algorithm
- Publishes `notification.intent` for matched users

**Communication**:
- Consumes: `rank.opportunity`
- Publishes: `notification.intent`

### 4. Notifier Service (`notifier/`)

**Purpose**: Delivers notifications through various channels.

**Responsibilities**:
- Rate limiting per user
- Daily notification budget management
- Multi-channel delivery (Telegram, Email, Push)
- Notification policies (quiet hours, preferences)

**Communication**:
- Consumes: `notification.intent`
- Sends: Telegram messages, emails, etc.

---

## Shared Module Design

The `shared/` module acts as the **shared kernel** — containing domain contracts that all services agree upon.

### Models (`shared/models/`)

SQLAlchemy ORM models define the database schema. All services import from here:

```python
# shared/models/base.py
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class BaseOrm(Base):
    __abstract__ = True
    id = Column(BigInteger, primary_key=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
```

### Events (`shared/events/`)

Queue/routing key names as constants:

```python
# shared/events/__init__.py
SCRAPE_RESOURCE_HUB = "scrape.resource_hub"
RANK_OPPORTUNITY = "rank.opportunity"
NOTIFICATION_INTENT = "notification.intent"
BACKGROUND_PROCESS_FEEDBACK = "background.process_feedback"
```

### Queues (`shared/queues/`)

Pydantic models for message payloads:

```python
# shared/queues/__init__.py
class RankOpportunityPayload(BaseModel):
    opportunity_id: int
    platform_name: str
    opportunity_type: str
    triggered_by: str = "scraper"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
```

---

## Infrastructure Layer

The `infra/` module provides **infrastructure adapters** that abstract external dependencies.

### PostgreSQL (`infra/postgres/`)

```python
# infra/postgres/session.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

engine = create_async_engine(settings.ASYNC_DATABASE_URL, pool_size=5)

async def get_db_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
```

### RabbitMQ (`infra/rabbitmq/`)

```python
# infra/rabbitmq/client.py
class RabbitMQClient:
    async def publish(self, routing_key: str, body: dict):
        """Publish message to exchange"""
        
    async def consume(self, queue: str, callback: Callable):
        """Start consuming from queue"""
```

### Redis (`infra/redis_adapter/`)

```python
# infra/redis_adapter/client.py
redis_client = aioredis.from_url(settings.REDIS_URL)

async def get_cached(key: str) -> Optional[str]:
    return await redis_client.get(key)
```

---

## Communication Patterns

### Event-Driven Flow

```
[Scraper] ──scrape.resource_hub──→ [Scheduler triggers scrape]
    │
    └──rank.opportunity──→ [Ranker] ──notification.intent──→ [Notifier]
                              │
                              └── (Match users, compute scores)
```

### Queue Message Structure

All queue messages follow this pattern:

```python
{
    "payload_type": "rank.opportunity",
    "data": {
        "opportunity_id": 123,
        "platform_name": "superteam",
        "opportunity_type": "bounty",
        "triggered_by": "scraper"
    },
    "metadata": {
        "timestamp": "2024-01-15T10:30:00Z",
        "correlation_id": "uuid-here"
    }
}
```

---

## Data Flow

### Complete User Journey

```
1. USER ONBOARDING
   Platform → API → DB (create profile)
            → RabbitMQ → Ranker (compute initial matches)
            → Notifier → Telegram (welcome message)

2. OPPORTUNITY DISCOVERY
   Scheduler → Scraper → Platform APIs
            → LLM Extraction
            → DB (save opportunity)
            → RabbitMQ → Ranker

3. MATCHING & RANKING
   Ranker ← rank.opportunity
         → Load opportunity from DB
         → Load eligible users from DB
         → Apply filters (skills, location, preferences)
         → Compute relevance scores
         → Publish notification intents

4. NOTIFICATION DELIVERY
   Notifier ← notification.intent
           → Apply policies (rate limit, budget)
           → Render message
           → Send via Telegram/Email

5. USER INTERACTION
   User → Telegram Bot → API (like/dislike)
       → RabbitMQ → background.process_feedback
       → Update user preferences
       → Recompute recommendations
```

---

## Layered Architecture (Per Service)

Each service follows a consistent layered architecture:

```
┌─────────────────────────────────────────────┐
│              CONTROLLERS                     │
│   (HTTP handlers, thin, no business logic)  │
└─────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────┐
│                SERVICES                      │
│   (Business logic, orchestration)           │
└─────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────┐
│              REPOSITORIES                    │
│   (Data access, SQL queries)                │
└─────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────┐
│           INFRASTRUCTURE                     │
│   (DB, Redis, RabbitMQ - from infra/)       │
└─────────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer | Responsibility | Example |
|-------|---------------|---------|
| **Controller** | Request parsing, validation, response formatting | `@router.get("/opportunities")` |
| **Service** | Business rules, orchestration, caching | `OpportunityService.get_ranked_for_user()` |
| **Repository** | Data persistence, SQL queries | `OpportunityRepository.find_active()` |
| **Infrastructure** | External system adapters | `RabbitMQClient.publish()` |

---

## Migration Strategy

### Phase 1: Extract Infrastructure (Week 1)

1. Create `infra/` module with PostgreSQL, RabbitMQ, Redis adapters
2. Create `shared/` module with models, schemas, events
3. Update imports in existing `server/` to use new modules

### Phase 2: Extract API Service (Week 2)

1. Create standalone `api/` service
2. Move controllers, services, repositories
3. Remove scheduler logic from API (if present)
4. Test independently with Docker

### Phase 3: Extract Scraper Service (Week 3)

1. Create `scraper/` service
2. Move platform adapters, scheduler, LLM agents
3. Implement queue consumer
4. Test scraping pipeline end-to-end

### Phase 4: Extract Ranker Service (Week 4)

1. Create `ranker/` service
2. Move matching and scoring logic
3. Implement rank consumer
4. Test matching accuracy

### Phase 5: Extract Notifier Service (Week 5)

1. Create `notifier/` service
2. Move notification policies and channels
3. Implement notification consumer
4. Test notification delivery

### Phase 6: Integration & Cleanup (Week 6)

1. Update Docker Compose for all services
2. Configure Traefik routing
3. Set up monitoring (Prometheus, Grafana)
4. Remove dead code from `server/`
5. Documentation update

---

## Lessons & Best Practices

### From Production Experience

1. **Start with Monolith, Extract Later**: The `server/` approach works for MVP. Extract when you hit scaling or team velocity issues.

2. **Shared Models are Gold**: Having a single source of truth for ORM models prevents drift between services.

3. **Queue Names as Constants**: Never hardcode queue names. Always import from `shared/events/`.

4. **Graceful Shutdown Matters**: Every service should handle SIGTERM properly:
   ```python
   signal.signal(signal.SIGTERM, signal_handler)
   ```

5. **Health Checks are Non-Negotiable**:
   ```python
   @app.get("/health")
   async def health():
       return {"status": "healthy", "db": await check_db(), "mq": await check_mq()}
   ```

6. **Correlation IDs for Tracing**: Pass correlation IDs through all queue messages for debugging.

7. **Dead Letter Queues (DLQ)**: Always configure DLQs for failed messages:
   ```python
   RANK_OPPORTUNITY_DLQ = "rank.opportunity_dlq"
   ```

8. **Environment-Based Config**: Use Pydantic Settings with validation:
   ```python
   class Settings(BaseSettings):
       ENVIRONMENT: Literal["development", "staging", "production"]
       DATABASE_URL: PostgresDsn
   ```

9. **Metrics from Day 1**: Prometheus metrics are cheap to add, expensive to retrofit.

10. **Feature Flags for Workers**: Use `WORKER_ID` to designate which container runs schedulers.

---

## Docker Compose Example

```yaml
services:
  api:
    build: ./api
    environment:
      PYTHONPATH: /app:/shared:/infra
    volumes:
      - ./shared:/shared:ro
      - ./infra:/infra:ro
    depends_on:
      - postgres
      - redis
      - rabbitmq

  scraper:
    build: ./scraper
    environment:
      PYTHONPATH: /app:/shared:/infra
    volumes:
      - ./shared:/shared:ro
      - ./infra:/infra:ro

  ranker:
    build: ./ranker
    environment:
      PYTHONPATH: /app:/shared:/infra
    volumes:
      - ./shared:/shared:ro
      - ./infra:/infra:ro

  notifier:
    build: ./notifier
    environment:
      PYTHONPATH: /app:/shared:/infra
    volumes:
      - ./shared:/shared:ro
      - ./infra:/infra:ro
```

---

## Summary

This architecture provides:

- **Scalability**: Each service scales independently
- **Maintainability**: Clear boundaries and responsibilities
- **Reliability**: Queue-based async processing with retries and DLQs
- **Developer Experience**: Shared models prevent code duplication
- **Observability**: Centralized logging, metrics, and tracing

Start with the hybrid `server/` approach for rapid iteration, then progressively extract services as the system grows.

---

*Document Version: 1.0*  
*Last Updated: January 2025*  
*Author: Architecture Review*
