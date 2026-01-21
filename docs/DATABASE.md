# Database Management & Setup

Avasara uses PostgreSQL as its primary relational data store with specialized tables for the personalized ranking system.

## Local Setup

1. **Start PostgreSQL**:
   ```bash
   docker-compose up -d postgres
   ```

2. **Initialize Schema**:
   Migrations are managed by Alembic. Run from the workspace root:
   ```bash
   # Using the API service container
   docker-compose exec api alembic upgrade head
   ```

---

## Core Schema Tables

### User & Opportunity Data
- `users_profiles`: Core user data and preferences.
- `opportunities`: Aggregated listings from various platforms.
- `user_opportunity_interactions`: Join table tracking likes, dislikes, and matches.
- `invite_codes`: System for tracking referral-based access.

### Ranking System Tables (New)
- `user_rank_snapshots`: Tracks ranking freshness per user
- `user_opportunity_rankings`: Stores ordered ranked opportunities per user

---

## Ranking System Schema

### `user_rank_snapshots`
Tracks when rankings were last computed for each user:
```sql
CREATE TABLE user_rank_snapshots (
    user_id BIGINT PRIMARY KEY,
    last_computed_at TIMESTAMP NOT NULL,
    reason TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1
);
```

### `user_opportunity_rankings`
Stores complete ranked opportunity lists per user:
```sql
CREATE TABLE user_opportunity_rankings (
    user_id BIGINT NOT NULL,
    opportunity_id BIGINT NOT NULL,
    rank_position INTEGER NOT NULL,
    score FLOAT NOT NULL,
    computed_at TIMESTAMP NOT NULL,
    PRIMARY KEY (user_id, opportunity_id)
);

CREATE INDEX idx_user_rank_position 
ON user_opportunity_rankings (user_id, rank_position);
```

---

## Performance Tuning

### Critical Indexes
We have optimized the database with the following indexes:
- `idx_opportunities_platform_lookup`: Composite index on `(platform_name, platform_id)` for fast duplicate detection.
- `idx_opportunities_active_deadline`: Optimized for the "For You" feed queries.
- `idx_user_rank_position`: Optimized for serving precomputed rankings by position.

### Connection Pooling
The system uses `SQLAlchemy` with `asyncpg`.
- **Pool Size**: Default 10.
- **Max Overflow**: 20.
- **Recycle**: 1 hour.

### Ranking System Performance
- **Ranking reads**: < 50ms (indexed by user_id, rank_position)
- **Ranking writes**: Asynchronous (doesn't block API)
- **Storage**: ~200 opportunities per user × 4KB = ~800KB per user ranking

---

## Backup & Restore

**Backup**:
```bash
pg_dump -U postgres avasara > backup.sql
```

**Restore**:
```bash
psql -U postgres avasara < backup.sql
```
