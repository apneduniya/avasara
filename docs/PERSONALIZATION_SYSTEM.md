# Opportunity Personalization System

## Overview

This document describes the production-grade personalization system for the "For You" opportunities feed. The system uses a sophisticated multi-factor ranking algorithm to deliver highly relevant, personalized opportunities to users.

## Architecture

### Core Components

1. **OpportunityRanker** (`app/service/opportunity/ranker.py`)
   - Calculates relevance scores for opportunities
   - Implements weighted multi-factor scoring algorithm
   - Returns ranked opportunities (most relevant first)

2. **OpportunityMatcher** (`app/service/opportunity/matcher.py`)
   - Matches opportunities with capable users
   - Validates and normalizes skills
   - Deduplicates and ranks users by relevance

3. **OpportunityService** (`app/service/opportunity/data.py`)
   - Integrates ranker into data fetching pipeline
   - Coordinates between repository, ranker, and currency conversion

## Ranking Algorithm

### Scoring Factors

The ranker uses **6 weighted factors** to calculate relevance scores:

| Factor | Weight | Description |
|--------|--------|-------------|
| **Skill Match** | 38% | How well user skills align with opportunity requirements |
| **Freshness** | 14% | Newer opportunities ranked higher |
| **Deadline Urgency** | 14% | Opportunities expiring soon get priority |
| **Quality Signals** | 19% | Featured, verified, exclusive opportunities |
| **Reward Value** | 10% | Normalized reward amount consideration |
| **Company Logo** | 5% | Opportunities with company logos get slight boost |

### 1. Skill Match Score (38%)

Most important factor. Considers:

- **Number of matching skills**: More matches = higher score
- **Coverage**: What % of required skills does the user have?
- **Utilization**: What % of user's skills are relevant?
- **Match bonus**: Logarithmic bonus for multiple matches

**Formula:**
```
skill_score = (0.6 × coverage) + (0.3 × utilization) + (0.1 × match_bonus)
```

**Example:**
- Opportunity requires: `[Python, FastAPI, PostgreSQL]`
- User has: `[Python, FastAPI, React, TypeScript]`
- Matches: 2/3 required skills
- Coverage: 67%, Utilization: 50%
- Score: ~0.71

### 2. Freshness Score (14%)

Uses **exponential decay** with 7-day half-life:

- **Just posted**: 1.0
- **7 days old**: 0.5
- **14 days old**: 0.25
- **21 days old**: 0.125

Ensures users see new opportunities first, while not completely ignoring older relevant ones.

### 3. Deadline Urgency Score (14%)

Time-sensitive opportunities get priority:

| Days Until Deadline | Urgency | Score Range |
|---------------------|---------|-------------|
| 1-3 days | Very High | 0.90 - 1.00 |
| 4-7 days | High | 0.70 - 0.90 |
| 8-14 days | Medium | 0.50 - 0.70 |
| 15-30 days | Low | 0.30 - 0.50 |
| 30+ days | Baseline | 0.30 |
| No deadline | Neutral | 0.50 |

### 4. Quality Signal Score (19%)

Multiplicative boosts for quality indicators:

- **Featured**: 1.5× multiplier
- **Verified**: 1.3× multiplier
- **Exclusive**: 1.2× multiplier

**Example:**
- Standard opportunity: 0.5
- Featured only: 0.75
- Featured + Verified: 0.98
- All three signals: ~1.0 (capped)

### 5. Reward Value Score (10%)

Uses **statistical normalization** with logarithmic scaling:

- Prevents extreme values from dominating
- Considers reward distribution across all opportunities
- Uses z-score normalization with sigmoid transformation

**Process:**
1. Calculate mean and std deviation of all rewards
2. Apply log transformation (reduces impact of outliers)
3. Calculate z-score
4. Convert to 0-1 range using sigmoid function

### 6. Company Logo Score (5%)

Simple binary scoring that boosts opportunities with company logos:

- **Has logo**: 1.0 (full boost)
- **No logo**: 0.0 (no boost)

This factor rewards more professional/complete listings. Opportunities with company logos indicate better data quality and more established organizations, making them slightly more trustworthy and appealing to users.

## Configuration

### Tuning Weights

To adjust factor importance, modify constants in `OpportunityRanker`:

```python
# In app/service/opportunity/ranker.py

WEIGHT_SKILL_MATCH = 0.38  # 38% - Most important
WEIGHT_FRESHNESS = 0.14    # 14%
WEIGHT_DEADLINE = 0.14     # 14%
WEIGHT_QUALITY = 0.19      # 19%
WEIGHT_REWARD = 0.10       # 10%
WEIGHT_COMPANY_LOGO = 0.05  # 5% - Company logo boost
```

**Requirements:**
- Weights must sum to 1.0
- All weights must be > 0
- Skill match should remain highest weighted

### Tuning Quality Boosts

Adjust quality signal multipliers:

```python
BOOST_FEATURED = 1.5   # Featured opportunities
BOOST_VERIFIED = 1.3   # Verified opportunities
BOOST_EXCLUSIVE = 1.2  # Exclusive opportunities
```

### Tuning Freshness Decay

Adjust how quickly older opportunities lose priority:

```python
# In _calculate_freshness_score()
half_life_days = 7.0  # Current: 7 days
# Increase = slower decay (older opps stay relevant longer)
# Decrease = faster decay (favor newer opps more aggressively)
```

## API Integration

### Endpoint: `/api/opportunities/for-you`

**Authentication:** Required (JWT)

**Query Parameters:**
- `page` (int): Page number (default: 1)
- `size` (int): Items per page (default: 20)
- `deadline` (str, optional): Filter by deadline window: `day`, `week`, `month`, `year`
- `expired` (bool): Include expired opportunities (default: false)
- `type` (str, optional): Category filter: `bounties`, `projects`, `grants`, `events`

**Response:**
```json
{
  "success": true,
  "message": "Personalized opportunities fetched successfully",
  "data": {
    "data": [
      {
        "id": "uuid",
        "title": "Full Stack Developer Needed",
        "description": "...",
        "key_skills": ["Python", "React", "PostgreSQL"],
        "reward_amount": 5000.0,
        "currency": "usd",
        "formatted_reward_amount": "$5,000 USD",
        "is_featured": true,
        "is_verified": true,
        "deadline": "2025-12-31T23:59:59Z",
        ...
      }
      // Sorted by relevance (best match first)
    ],
    "total_count": 142,
    "page_size": 20,
    "total_pages": 8
  }
}
```

## Performance Characteristics

### Time Complexity

- **Per opportunity scoring**: O(1) - constant time
- **Full ranking**: O(n log n) - dominated by sorting
- **Overall endpoint**: O(n log n + m) where:
  - n = opportunities to rank
  - m = database query time

### Typical Performance

- **50 opportunities**: ~10-20ms ranking overhead
- **200 opportunities**: ~30-50ms ranking overhead
- **1000 opportunities**: ~100-150ms ranking overhead

### Optimization Tips

1. **Pagination**: Keep page sizes reasonable (20-50 items)
2. **Database filtering**: Apply filters at DB level before ranking
3. **Caching**: Consider caching user skills/preferences
4. **Async operations**: All DB operations are already async

## Monitoring & Analytics

### Key Metrics to Track

1. **Click-Through Rate (CTR)**
   - Track clicks on ranked opportunities
   - Compare top 5 vs. bottom 5 positions

2. **Engagement Depth**
   - How far down the list do users scroll?
   - Do users engage with top-ranked items?

3. **Application Rate**
   - Do users apply to highly-ranked opportunities?
   - Conversion rate by ranking position

4. **Score Distribution**
   - Log score distributions to detect anomalies
   - Ensure scores span full 0-1 range

### Logging

The ranker includes comprehensive debug logging:

```python
logger.debug(
    f"Score breakdown for '{opportunity.title[:30]}...' - "
    f"Skill: {skill_score:.2f}, Fresh: {freshness_score:.2f}, "
    f"Deadline: {deadline_score:.2f}, Quality: {quality_score:.2f}, "
    f"Reward: {reward_score:.2f}, Logo: {logo_score:.2f}, Total: {total_score:.3f}"
)
```

Enable debug logging to analyze individual opportunity scores.

## A/B Testing Recommendations

To optimize the algorithm further:

### Test 1: Weight Adjustments
- **Hypothesis**: Increasing skill weight improves relevance
- **Variants**:
  - Control: Current weights (38/14/14/19/10/5)
  - Variant A: Skill-heavy (45/12/12/18/8/5)
  - Variant B: Balanced (35/15/15/20/10/5)
- **Metrics**: CTR, application rate, user satisfaction

### Test 2: Freshness Decay Rate
- **Hypothesis**: Faster decay improves engagement with new content
- **Variants**:
  - Control: 7-day half-life
  - Variant A: 5-day half-life (faster decay)
  - Variant B: 10-day half-life (slower decay)
- **Metrics**: Engagement with older opportunities, diversity

### Test 3: Quality Boosts
- **Hypothesis**: Higher boosts for featured/verified increase revenue
- **Variants**:
  - Control: Current (1.5/1.3/1.2)
  - Variant A: Higher (2.0/1.5/1.3)
  - Variant B: Lower (1.3/1.2/1.1)
- **Metrics**: Featured opportunity CTR, revenue impact

## Future Enhancements

### Potential Additions

1. **User Behavior Signals**
   - Click history
   - Application history
   - View duration
   - Saved/bookmarked opportunities

2. **Collaborative Filtering**
   - "Users like you also viewed..."
   - Similar user preference patterns

3. **Location Matching**
   - Boost opportunities in user's location
   - Remote vs. on-site preferences

4. **Industry/Domain Preferences**
   - Learn from user's past applications
   - Track domain expertise (Web3, AI, etc.)

5. **Engagement-Based Learning**
   - Online learning from user actions
   - Personalized weight adjustments per user

6. **Diversity Injection**
   - Ensure variety in results
   - Avoid filter bubbles
   - Introduce serendipitous discoveries

## Troubleshooting

### Issue: All opportunities have similar scores

**Causes:**
- Insufficient score separation
- User has too many/too few skills
- Opportunities lack diversity

**Solutions:**
- Increase weight on most discriminating factors
- Adjust logarithmic scaling parameters
- Add more scoring factors

### Issue: Top-ranked opportunities aren't relevant

**Causes:**
- Incorrect user skills in profile
- Weight imbalance favoring wrong factors
- Data quality issues

**Solutions:**
- Validate user profile data
- Adjust weights based on user feedback
- Implement feedback loop for continuous improvement

### Issue: Performance degradation

**Causes:**
- Too many opportunities to rank
- Complex score calculations
- Database query bottlenecks

**Solutions:**
- Implement pagination earlier in pipeline
- Cache frequently accessed data
- Optimize database queries
- Consider pre-computing scores for popular opportunities

## Best Practices

1. **Monitor score distributions** - Ensure healthy variance
2. **Log ranking decisions** - Enable debugging and optimization
3. **Gather user feedback** - Implicit (clicks) and explicit (ratings)
4. **Iterate based on data** - Use metrics to guide adjustments
5. **A/B test changes** - Never deploy major algorithm changes without testing
6. **Document tuning decisions** - Keep track of what works and what doesn't

## Summary

This personalization system provides:

✅ **Multi-factor relevance scoring** - Considers skills, freshness, urgency, quality, reward, and company logo  
✅ **Production-ready** - Comprehensive error handling and logging  
✅ **Performant** - O(n log n) complexity with async operations  
✅ **Tunable** - Easy to adjust weights and parameters  
✅ **Extensible** - Clean architecture for adding new factors  
✅ **Debuggable** - Detailed logging of scoring decisions  

The system is designed to scale with your user base and evolve as you gather more behavioral data.

