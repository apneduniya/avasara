# Database Management & Setup

Avasara uses PostgreSQL as its primary relational data store.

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

- `users_profiles`: Core user data and preferences.
- `opportunities`: Aggregated listings from various platforms.
- `user_opportunity_interactions`: Join table tracking likes, dislikes, and matches.
- `invite_codes`: System for tracking referral-based access.

---

## Performance Tuning

### Critical Indexes
We have optimized the `opportunities` table with the following indexes:
- `idx_opportunities_platform_lookup`: Composite index on `(platform_name, platform_id)` for fast duplicate detection.
- `idx_opportunities_active_deadline`: Optimized for the "For You" feed queries.

### Connection Pooling
The system uses `SQLAlchemy` with `asyncpg`.
- **Pool Size**: Default 10.
- **Max Overflow**: 20.
- **Recycle**: 1 hour.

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
