# Database Setup Guide

This guide explains how to set up tables in a new database for both the **server** (Python/FastAPI) and **platform** (Next.js/better-auth) sides.

## Server Side (Python/FastAPI with Alembic)

### Step 1: Update Database Configuration

You have two options:

**Option A: Update `alembic.ini` directly**
```ini
sqlalchemy.url = postgresql://user:password@host:port/database_name?sslmode=require
```

**Option B: Use Environment Variables (Recommended)**
Set the `DATABASE_URL` environment variable:
```bash
export DATABASE_URL="postgresql://user:password@host:port/database_name?sslmode=require"
```

Or update `.env` file:
```env
DATABASE_URL=postgresql://user:password@host:port/database_name?sslmode=require
```

### Step 2: Create Your Models

Create your SQLAlchemy models in `server/app/models/` following the existing pattern:

```python
# server/app/models/your_model.py
from app.models.core.base import BaseOrm
from sqlalchemy import Column, String, Integer

class YourModelOrm(BaseOrm):
    __tablename__ = "your_table"
    
    name = Column(String, nullable=False)
    # ... other columns
```

### Step 3: Register Models in Alembic

Import your new models in `server/alembic/env.py`:

```python
# Add to the imports section
from app.models.your_model import YourModelOrm
```

### Step 4: Generate Migration

From the `server/` directory:

```bash
# Generate a new migration
alembic revision --autogenerate -m "description of your changes"

# This creates a new file in alembic/versions/
```

### Step 5: Review and Run Migration

1. **Review** the generated migration file in `alembic/versions/`
2. **Run** the migration:
   ```bash
   alembic upgrade head
   ```

### Step 6: Verify

Check that tables were created:
```bash
# Connect to your database and verify
psql -h host -U user -d database_name -c "\dt"
```

---

## Platform Side (Next.js with better-auth)

### Step 1: Update Database Connection

Update the database configuration in `platform/lib/auth.ts`:

```typescript
const config = {
  user: "your_user",
  password: process.env.PG_PASSWORD || "",
  host: "your_host",
  port: 25060,
  database: "your_database_name", // Update this
  ssl: {
    rejectUnauthorized: true,
    ca: process.env.PG_CA || "",
  },
};
```

### Step 2: Run better-auth Migrations

better-auth automatically manages its own tables. When you start the Next.js app, better-auth will:

1. **Auto-detect** if tables need to be created
2. **Generate** migration files in `platform/better-auth_migrations/`
3. **Apply** migrations automatically on first run

### Step 3: Manual Migration (if needed)

If you need to manually trigger migrations:

```bash
cd platform

# better-auth will create tables automatically when the app starts
# Or you can use the better-auth CLI if available:
npx better-auth migrate
```

### Step 4: Verify

The following tables should be created:
- `user` - User accounts
- `session` - User sessions
- `account` - OAuth accounts
- `verification` - Email verification tokens

Check in your database:
```sql
SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_name IN ('user', 'session', 'account', 'verification');
```

---

## Quick Reference Commands

### Server Side
```bash
cd server

# Generate migration
alembic revision --autogenerate -m "your message"

# Apply migrations
alembic upgrade head

# Rollback last migration
alembic downgrade -1

# Check current revision
alembic current

# View migration history
alembic history
```

### Platform Side
```bash
cd platform

# Start dev server (auto-runs migrations)
npm run dev

# Build (migrations run during build)
npm run build
```

---

## Important Notes

1. **Server models** use Alembic for migrations - always create migrations for schema changes
2. **Platform auth tables** are managed by better-auth automatically
3. **Never manually edit** better-auth migration files - they're auto-generated
4. **Always backup** your database before running migrations in production
5. **Test migrations** in a development environment first

---

## Troubleshooting

### Server: "Target database is not up to date"
```bash
# Check current revision
alembic current

# Upgrade to latest
alembic upgrade head
```

### Platform: "Table already exists"
better-auth handles this automatically. If you see errors, check:
- Database connection credentials
- SSL certificate (if using SSL)
- Database permissions

### Both: Connection Issues
- Verify database credentials
- Check network connectivity
- Ensure SSL settings match your database provider
- Verify firewall rules allow connections

