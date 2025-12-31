# /for-you Page Performance Optimization Plan

## Current Performance Issues

- **Initial Load**: 6-7 seconds
- **After Cache**: 3.5 seconds
- **Target**: < 1 second (initial), < 500ms (cached)

## Root Cause Analysis

### 1. Database Query Performance (Major Bottleneck)
**Location**: `server/app/repository/opportunity.py:208`

**Problem**: Using `key_skills.contains()` on a TEXT column without proper indexing
```python
skill_conditions = [OpportunityOrm.key_skills.contains(skill) for skill in skills]
```

**Impact**: Full table scan for each skill match - extremely slow on large datasets

**Solution**: 
- Add GIN index on `key_skills` column for fast text search
- Consider normalizing skills into a separate junction table for better query performance
- Use PostgreSQL full-text search with `tsvector` if staying with text column

### 2. Sequential Currency Conversions (Major Bottleneck)
**Location**: `server/app/service/opportunity/data.py:335`

**Problem**: Converting currencies one-by-one in a loop, even though API fetches all rates at once
```python
for opp in opportunities:
    converted_amount = await converter.convert(...)  # Sequential!
```

**Impact**: Each conversion triggers a potential API call (if cache miss), adding 100-500ms per opportunity

**Solution**: Batch currency conversions - fetch exchange rates once, convert all opportunities in parallel

### 3. Multiple Sequential Database Queries
**Location**: `server/app/service/opportunity/data.py:157-303`

**Problem**: Sequential queries:
1. User profile fetch
2. Opportunities query  
3. User feedback patterns (dislikes)
4. User interactions

**Impact**: Each query adds 50-200ms latency

**Solution**: Parallelize independent queries using `asyncio.gather()`

### 4. Synchronous Recompute on Cache Miss
**Location**: `server/app/controllers/opportunity.py:176`

**Problem**: When cache misses, it does synchronous recompute which blocks the request
```python
await self.recompute_service.recompute_for_user(...)  # Blocks!
```

**Impact**: First-time users wait 6-7 seconds

**Solution**: Always return cached data (even if stale) and trigger background refresh

### 5. Expensive Ranking Algorithm
**Location**: `server/app/service/opportunity/ranker.py:44`

**Problem**: Ranking runs on potentially large datasets (all matching opportunities before pagination)

**Impact**: CPU-intensive operation on large result sets

**Solution**: 
- Pre-compute rankings and store in cache
- Limit ranking to top N results (e.g., top 1000) before pagination
- Consider moving ranking to background job

### 6. Frontend Tracking Overhead
**Location**: `platform/components/sections/dashboard/opportunities.tsx:50-82`

**Problem**: Multiple PostHog tracking calls on every render

**Impact**: Adds 50-100ms per page load

**Solution**: Defer tracking calls, batch them, or move to background

## Optimization Implementation Plan

### Phase 1: Quick Wins (Expected: 2-3x improvement)

#### 1.1 Add Database Index
```sql
-- Add GIN index for fast text search on key_skills
CREATE INDEX CONCURRENTLY idx_opportunities_key_skills_gin 
ON opportunities USING gin (key_skills gin_trgm_ops);

-- Or if using PostgreSQL 12+, use pg_trgm extension
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX CONCURRENTLY idx_opportunities_key_skills_trgm 
ON opportunities USING gin (key_skills gin_trgm_ops);
```

**Expected Impact**: 50-70% reduction in query time

#### 1.2 Batch Currency Conversions
Refactor `_convert_and_format_opportunities` to:
- Group opportunities by source currency
- Fetch exchange rates once per unique currency pair
- Convert all opportunities in parallel using `asyncio.gather()`

**Expected Impact**: 60-80% reduction in currency conversion time

#### 1.3 Parallelize Database Queries
Use `asyncio.gather()` to fetch:
- User profile
- User feedback patterns  
- User interactions

in parallel instead of sequentially.

**Expected Impact**: 40-60% reduction in total query time

#### 1.4 Increase Cache TTL
Change `REDIS_FOR_YOU_TTL` from 10 minutes to 30 minutes (or even 1 hour)

**Expected Impact**: More cache hits, fewer expensive recomputes

### Phase 2: Architecture Improvements (Expected: 3-5x improvement)

#### 2.1 Pre-compute Rankings
- Store ranked opportunities in cache (not just raw data)
- Background job refreshes rankings every 15-30 minutes
- Endpoint just returns cached ranked results

**Expected Impact**: Eliminates ranking computation from request path

#### 2.2 Optimize Database Schema
Consider normalizing `key_skills` into a separate `opportunity_skills` table:
```sql
CREATE TABLE opportunity_skills (
    opportunity_id INTEGER REFERENCES opportunities(id),
    skill VARCHAR(100),
    PRIMARY KEY (opportunity_id, skill)
);
CREATE INDEX idx_opportunity_skills_skill ON opportunity_skills(skill);
```

**Expected Impact**: Much faster skill-based queries with proper indexes

#### 2.3 Smart Cache Strategy
- Always return cached data immediately (even if stale)
- Trigger background refresh in parallel
- Use stale-while-revalidate pattern

**Expected Impact**: Eliminates blocking on cache miss

#### 2.4 Limit Ranking Dataset
- Only rank top 1000 matching opportunities
- Apply pagination after ranking
- Store top-ranked results in cache

**Expected Impact**: Faster ranking on smaller datasets

### Phase 3: Advanced Optimizations (Expected: 5-10x improvement)

#### 3.1 Materialized Views
Create materialized view for pre-computed skill matches:
```sql
CREATE MATERIALIZED VIEW mv_opportunity_skill_matches AS
SELECT o.*, s.skill
FROM opportunities o
CROSS JOIN LATERAL unnest(string_to_array(o.key_skills, ',')) AS s(skill);

CREATE INDEX idx_mv_skill_matches ON mv_opportunity_skill_matches(skill);
```

Refresh periodically (every 15-30 minutes)

#### 3.2 CDN/Edge Caching
Cache personalized results at edge (Cloudflare, Vercel Edge)
- Cache key: `user_id:page:type:deadline`
- TTL: 5-10 minutes

#### 3.3 Database Read Replicas
Use read replicas for opportunity queries to reduce load on primary

#### 3.4 Defer Non-Critical Operations
- Move PostHog tracking to background
- Defer user interaction fetching (can be lazy-loaded)
- Move feedback pattern extraction to background

## Implementation Priority

### Immediate (This Week)
1. ✅ Add database index on `key_skills`
2. ✅ Batch currency conversions
3. ✅ Parallelize database queries
4. ✅ Increase cache TTL to 30 minutes

**Expected Result**: 2-3x improvement (3.5s → 1-1.5s cached, 6s → 2-3s initial)

### Short-term (Next 2 Weeks)
1. Pre-compute rankings in background
2. Smart cache strategy (stale-while-revalidate)
3. Limit ranking dataset size

**Expected Result**: 3-5x improvement (1s → 300-500ms cached, 2s → 600ms-1s initial)

### Long-term (Next Month)
1. Database schema normalization
2. Materialized views
3. Edge caching

**Expected Result**: 5-10x improvement (< 500ms cached, < 1s initial)

## Monitoring & Validation

### Key Metrics to Track
- Response time (p50, p95, p99)
- Cache hit rate
- Database query time
- Currency conversion time
- Ranking computation time

### Success Criteria
- **Cached requests**: < 500ms (p95)
- **Initial requests**: < 1s (p95)
- **Cache hit rate**: > 80%

## Code Changes Required

### High Priority Files
1. `server/app/repository/opportunity.py` - Add index, optimize query
2. `server/app/service/opportunity/data.py` - Batch conversions, parallelize queries
3. `server/app/controllers/opportunity.py` - Smart cache strategy
4. `server/app/service/opportunity/cache.py` - Increase TTL
5. `server/alembic/versions/` - Add migration for index

### Medium Priority Files
1. `server/app/service/opportunity/recompute.py` - Background ranking
2. `server/app/service/opportunity/ranker.py` - Optimize algorithm
3. `platform/components/sections/dashboard/opportunities.tsx` - Defer tracking

## Risk Assessment

### Low Risk
- Adding database indexes (can be done concurrently)
- Increasing cache TTL
- Batching currency conversions

### Medium Risk
- Parallelizing queries (need error handling)
- Smart cache strategy (edge cases)

### High Risk
- Database schema changes (requires migration)
- Materialized views (maintenance overhead)

## Next Steps

1. **Start with Phase 1 optimizations** (quick wins)
2. **Measure impact** after each change
3. **Iterate** based on results
4. **Proceed to Phase 2** if Phase 1 doesn't meet targets

