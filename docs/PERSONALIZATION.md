# Opportunity Personalization System

## Overview
Avasara uses an **asynchronous, event-driven ranking system** to personalize the "For You" feed. Rankings are computed at write-time and served instantly at read-time.

## Architecture Principles

### Write-Time Ranking (Asynchronous)
- **Ranker Service** computes relevance scores using multi-factor algorithm
- Rankings are **persisted to database tables** for instant serving
- Triggered by: new opportunities, profile changes, user feedback

### Read-Time Ordering (Synchronous)  
- **API serves precomputed rankings** from database (< 200ms)
- **Intelligent fallbacks** when no ranking exists
- **In-memory filtering** for deadline/type parameters

## Scoring Factors (Multi-Factor Algorithm)

| Factor | Weight | Description |
|--------|--------|-------------|
| **Skill Match** | 40% | Primary signal: alignment between user skills and opportunity requirements. |
| **Quality Signals** | 20% | Boosts for `is_featured`, `is_verified`, and `exclusive` flags. |
| **Freshness** | 15% | Exponential decay ensuring new content stays on top. |
| **Deadline Urgency** | 15% | Priority for opportunities expiring within 1-7 days. |
| **Reward Value** | 10% | Statistical normalization of currency-adjusted rewards. |

---

## Database Architecture

### `user_rank_snapshots`
Tracks ranking freshness per user:
```sql
CREATE TABLE user_rank_snapshots (
    user_id BIGINT PRIMARY KEY,
    last_computed_at TIMESTAMP NOT NULL,
    reason TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1
);
```

### `user_opportunity_rankings`  
Stores ordered ranked opportunities per user:
```sql
CREATE TABLE user_opportunity_rankings (
    user_id BIGINT NOT NULL,
    opportunity_id BIGINT NOT NULL,
    rank_position INTEGER NOT NULL,
    score FLOAT NOT NULL,
    computed_at TIMESTAMP NOT NULL,
    PRIMARY KEY (user_id, opportunity_id)
);
```

## Event Flow

```
1. Trigger Event (scrape/profile/feedback)
   ↓
2. rank.opportunity queue
   ↓  
3. Ranker computes & persists rankings
   ↓
4. API serves precomputed data instantly
```

## Trigger Types & Debouncing

### Profile Changes
- **Skills**: Immediate recompute (critical for personalization)
- **Preferences**: 5-minute debounce (less critical)

### User Feedback  
- **Likes/Dislikes**: 15-minute debounce (accumulate feedback)

### New Opportunities
- **Scraping**: No debounce (highest priority)

---

## Technical Implementation

- **Service**: `ranker/app/service/ranking.py` (RankingService)
- **Logic**: The `OpportunityRanker` class computes scores, `RankingService` persists them
- **Integration**:
    1. Scraper saves a new opportunity and publishes `rank.opportunity`
    2. Ranker service computes rankings for all matching users
    3. Rankings are persisted to database tables
    4. API serves precomputed rankings instantly

---

## Performance Characteristics

- **Response Time**: < 200ms (precomputed data)
- **Ranking Computation**: Asynchronous (doesn't block API)
- **Fallback Response**: < 500ms (database queries only)
- **Cache Miss Recovery**: Background recompute triggered automatically

Ranking 100 opportunities for a single user typically takes < 50ms. The system scales by processing rankings asynchronously and serving precomputed results.
