# Opportunity Personalization System

## Overview
Avasara uses a weighted multi-factor ranking algorithm to personalize the "For You" feed. This logic is encapsulated in the **Ranker Service**.

## Scoring Factors (The 6-Factor Model)

| Factor | Weight | Description |
|--------|--------|-------------|
| **Skill Match** | 38% | Primary signal: alignment between user skills and opportunity requirements. |
| **Quality Signals** | 19% | Boosts for `is_featured`, `is_verified`, and `exclusive` flags. |
| **Freshness** | 14% | Exponential decay (7-day half-life) ensuring new content stays on top. |
| **Deadline Urgency** | 14% | Priority for opportunities expiring within 1-7 days. |
| **Reward Value** | 10% | Statistical normalization of currency-adjusted rewards. |
| **Company Logo** | 5% | Minor boost for listings with complete branding. |

---

## Technical Implementation

- **Service**: `ranker/app/service/ranker.py`
- **Logic**: The `OpportunityRanker` class computes a total score between `0.0` and `1.0`.
- **Integration**:
    1. Scraper saves a new opportunity.
    2. Event `rank.opportunity` is published.
    3. Ranker service consumes the event and computes matches for all active users.
    4. Match results are saved to `user_opportunity_interactions`.

---

## Configuration & Tuning

Weights can be adjusted in `ranker/app/service/ranker.py`:
```python
WEIGHT_SKILL_MATCH = 0.38
WEIGHT_QUALITY = 0.19
WEIGHT_FRESHNESS = 0.14
# ... etc
```

### Quality Multipliers:
- **Featured**: 1.5x
- **Verified**: 1.3x
- **Exclusive**: 1.2x

---

## Performance
Ranking 100 opportunities for a single user typically takes < 50ms. The system scales by processing user-opportunity pairs in parallel batches using the Ranker microservice.
