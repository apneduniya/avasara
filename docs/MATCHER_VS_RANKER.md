# Matcher vs Ranker: Key Differences

## Quick Summary

| Aspect | **Matcher** | **Ranker** |
|--------|-------------|------------|
| **Direction** | Opportunity → Users | User → Opportunities |
| **Input** | 1 opportunity | Many opportunities + 1 user |
| **Output** | List of capable users | Ranked list of opportunities |
| **Use Case** | "Who should we notify?" | "What should I show this user?" |
| **Complexity** | Simple skill matching | Multi-factor scoring algorithm |

---

## Matcher (`opportunity/matcher.py`)

### Purpose
**Find users who can do a specific opportunity**

### Flow
```
1 Opportunity → Matcher → [User1, User2, User3, ...]
```

### When to Use
- **Notifications**: "New opportunity posted, who should we notify?"
- **Admin tools**: "Show me all users qualified for this grant"
- **Analytics**: "How many users match this opportunity?"
- **Outbound matching**: Opportunity-centric

### Example
```python
# You have a new opportunity
opportunity = OpportunitySchema(
    title="FastAPI Developer Needed",
    key_skills=["Python", "FastAPI", "PostgreSQL"]
)

# Find users who can do it
matcher = OpportunityMatcher()
capable_users = await matcher.match_opportunity_with_users_by_key_skills(opportunity)

# Result: [User A (has all 3 skills), User B (has 2 skills), User C (has 1 skill)]
# Sorted by relevance (best match first)
```

### Algorithm
1. Validate opportunity skills
2. For each skill, fetch users who have that skill
3. Deduplicate users
4. Filter by minimum skill overlap
5. Rank users by number of matching skills
6. Return sorted list

**Scoring**: Simple - just counts matching skills

---

## Ranker (`opportunity/ranker.py`)

### Purpose
**Rank opportunities by relevance to a specific user**

### Flow
```
Many Opportunities + 1 User → Ranker → [Best Opp, 2nd Best, 3rd Best, ...]
```

### When to Use
- **"For You" feed**: Personalized opportunity recommendations
- **User dashboard**: Show most relevant opportunities first
- **Search results**: Sort by relevance, not just date
- **Inbound matching**: User-centric

### Example
```python
# User has these skills
user_skills = ["Python", "React", "TypeScript"]

# You have 100 opportunities
opportunities = [opp1, opp2, opp3, ..., opp100]

# Rank them by relevance
ranker = OpportunityRanker()
ranked = ranker.rank_opportunities(opportunities, user_skills)

# Result: [Most relevant opp, 2nd most relevant, ...]
# Sorted by comprehensive relevance score
```

### Algorithm
**5-factor weighted scoring:**
1. **Skill Match (40%)** - How well user skills match requirements
2. **Freshness (15%)** - Newer opportunities ranked higher
3. **Deadline Urgency (15%)** - Expiring soon = higher priority
4. **Quality Signals (20%)** - Featured/Verified/Exclusive boost
5. **Reward Value (10%)** - Normalized reward consideration

**Scoring**: Sophisticated - multi-factor weighted algorithm

---

## Visual Comparison

### Matcher Flow
```
┌─────────────────┐
│  1 Opportunity   │
│  (FastAPI job)   │
└────────┬─────────┘
         │
         ▼
┌─────────────────┐
│    Matcher      │
│  (finds users)  │
└────────┬─────────┘
         │
         ▼
┌─────────────────┐
│  User A (3/3)   │ ← Best match
│  User B (2/3)   │
│  User C (1/3)   │
└─────────────────┘
```

### Ranker Flow
```
┌─────────────────┐
│  User Skills    │
│  [Python, React]│
└────────┬─────────┘
         │
         ▼
┌─────────────────┐
│  100 Opps      │
│  [opp1, opp2...]│
└────────┬─────────┘
         │
         ▼
┌─────────────────┐
│    Ranker       │
│  (scores & sorts)│
└────────┬─────────┘
         │
         ▼
┌─────────────────┐
│  Opp 42 (0.89)  │ ← Best match
│  Opp 15 (0.76)  │
│  Opp 88 (0.71)  │
└─────────────────┘
```

---

## Real-World Usage

### Scenario 1: New Opportunity Posted
```python
# Use MATCHER
new_opportunity = save_new_opportunity(...)
capable_users = await matcher.match_opportunity_with_users_by_key_skills(new_opportunity)

# Notify top 10 users
for user in capable_users[:10]:
    send_notification(user, new_opportunity)
```

### Scenario 2: User Opens Dashboard
```python
# Use RANKER
user_skills = get_user_skills(user_id)
all_opportunities = await get_all_opportunities()

# Show personalized feed
ranked_opportunities = ranker.rank_opportunities(all_opportunities, user_skills)
return ranked_opportunities[:20]  # Top 20 most relevant
```

---

## Why Both?

They solve **complementary problems**:

1. **Matcher**: "Push" model - proactively find users for opportunities
2. **Ranker**: "Pull" model - personalize what users see when they visit

**Both are needed** for a complete platform:
- Matcher = Outbound notifications, admin tools
- Ranker = Inbound personalization, user experience

---

## Current Integration

### Matcher
- ✅ Used in: Opportunity notification systems
- ✅ Used in: Admin analytics ("who can do this?")
- ✅ Enhanced with: Deduplication, relevance ranking

### Ranker
- ✅ Used in: `/api/opportunities/for-you` endpoint
- ✅ Used in: User dashboard personalization
- ✅ Integrated in: `OpportunityService.get_opportunities_for_user()`

---

## Summary

| Question | Answer |
|----------|--------|
| **"Who can do this opportunity?"** | Use **Matcher** |
| **"What opportunities should I show this user?"** | Use **Ranker** |
| **"Notify users about new opportunity"** | Use **Matcher** |
| **"Personalize user's feed"** | Use **Ranker** |
| **"Find best users for opportunity"** | Use **Matcher** |
| **"Sort opportunities by relevance"** | Use **Ranker** |

**They're not competitors - they're complementary tools for different use cases!** 🎯

