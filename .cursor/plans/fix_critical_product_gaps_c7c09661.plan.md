---
name: Fix Critical Product Gaps
overview: "Implement fixes for all 5 critical product gaps: onboarding flow, notification controls, skills taxonomy, feedback loop, and cold start problem. Includes database migrations, new handlers, and service layer updates."
todos:
  - id: migration
    content: Create Alembic migration for user preferences (onboarding, notifications)
    status: completed
  - id: schemas
    content: Update UserProfile schema and ORM models with new fields
    status: completed
    dependencies:
      - migration
  - id: onboarding_suite
    content: Create onboarding message suite in shared/messages/
    status: completed
  - id: guidance_suite
    content: Create guidance message suite for cold start users
    status: completed
  - id: controls_handler
    content: Implement /pause, /resume, /frequency commands in Telegram bot
    status: completed
    dependencies:
      - schemas
  - id: feedback_handler
    content: Create feedback handler with inline keyboards (thumbs up/down)
    status: completed
  - id: skill_synonyms
    content: Create skill synonyms and hierarchy mapping
    status: completed
  - id: matcher_update
    content: Update matcher with fuzzy matching and min_skill_overlap = 2
    status: completed
    dependencies:
      - skill_synonyms
  - id: preference_api
    content: Add notification preferences API endpoints in backend
    status: completed
    dependencies:
      - schemas
  - id: feedback_api
    content: Add feedback API endpoints for opportunity ratings
    status: completed
  - id: ranker_feedback
    content: Integrate feedback into ranking algorithm (7th factor)
    status: completed
    dependencies:
      - feedback_api
  - id: cold_start_service
    content: Implement cold start service for new users (trending opps)
    status: completed
  - id: notification_format
    content: Update notification format with match reasoning
    status: completed
  - id: notification_filter
    content: Add notification filtering based on user preferences
    status: completed
    dependencies:
      - preference_api
  - id: register_handlers
    content: Register new handlers in telegram bot __init__.py
    status: completed
    dependencies:
      - controls_handler
      - feedback_handler
  - id: testing
    content: Test all flows (onboarding, controls, matching, feedback, cold start)
    status: pending
    dependencies:
      - register_handlers
      - notification_filter
      - cold_start_service
---

# Fix All Critical Product Gaps

This plan implements production-ready fixes for the 5 critical product gaps identified in PRODUCT_STRATEGY.md.---

## Architecture Overview

```mermaid
graph TB
    subgraph database [Database Layer]
        migration[Alembic Migration]
        userProfile[users_profiles table]
        interaction[user_opportunity_interaction table]
    end
    
    subgraph backend [Backend - FastAPI Server]
        userAPI[User Profile API]
        matcherService[Opportunity Matcher]
        skillTaxonomy[Skills Taxonomy]
        feedbackAPI[Feedback API]
    end
    
    subgraph telegram [Telegram Bot]
        onboardingHandler[Onboarding Handler]
        controlsHandler[Controls Handler]
        feedbackHandler[Feedback Handler]
        messageSuite[Message Suites]
    end
    
    migration --> userProfile
    migration --> interaction
    userProfile --> userAPI
    userAPI --> telegram
    matcherService --> skillTaxonomy
    skillTaxonomy --> matcherService
    feedbackAPI --> interaction
    telegram --> backend
    messageSuite --> onboardingHandler
    messageSuite --> controlsHandler
```

---

## Gap 1: Onboarding Flow (Priority 1)

### Database Changes

**Migration:** [`server/alembic/versions/TIMESTAMP_add_user_preferences.py`](server/alembic/versions/TIMESTAMP_add_user_preferences.py)Add columns to `users_profiles`:

- `onboarding_completed` (Boolean, default False)
- `onboarding_completed_at` (DateTime, nullable)
- `notifications_paused` (Boolean, default False)
- `notification_frequency` (String, default 'realtime': realtime/daily/weekly)

### Message Suite Implementation

**New File:** [`shared/messages/onboarding.py`](shared/messages/onboarding.py)Create 4-message onboarding suite with delays:

```python
FIRST_TOUCH_CONNECTION_SUITE = MessageSuite(
    suite_id="first_touch_connection",
    stage=UserStage.FIRST_TOUCH,
    platform=Platform.TELEGRAM,
    messages=[
        Message(content="✅ *Telegram connected*\n\nYou'll now receive relevant opportunities here.", delay_seconds=0),
        Message(content="What we'll send you 👇\n\n• Opportunities matched to your skills\n• Bounties, grants, jobs, hackathons\n• No spam — only when it's relevant", delay_seconds=2),
        Message(content="📌 *What to expect*\n\n• 2–5 alerts per day (max)\n• Real-time, time-sensitive\n• You can pause anytime with /pause", delay_seconds=4),
        Message(content="You're all set 🚀\nWe'll notify you as soon as something good drops.", delay_seconds=6),
    ]
)
```



### Handler Update

**Update:** [`telegram-bot/app/handlers/base.py`](telegram-bot/app/handlers/base.py)Modify `/start connect_telegram` handler to:

1. Call existing MessageSender.send_suite() (already implemented at line 52)
2. Mark onboarding as completed via API call to backend
3. The MessageSender already handles delays (line 52 shows it's used)

---

## Gap 2: Notification Controls (Priority 1)

### New Telegram Handler

**New File:** [`telegram-bot/app/handlers/controls.py`](telegram-bot/app/handlers/controls.py)Implement commands:

- `/pause` - Pause all notifications
- `/resume` - Resume notifications
- `/frequency` - Show frequency options
- `/daily` - Switch to daily digest
- `/realtime` - Switch to real-time alerts
- `/weekly` - Switch to weekly summary

Each command calls backend API to update user preferences.

### Backend API Endpoints

**Update:** [`server/app/controllers/users_profile.py`](server/app/controllers/users_profile.py)Add new endpoints:

- `PUT /users/preferences/notifications` - Update notification preferences
- `GET /users/preferences/notifications` - Get current preferences

### Service Layer

**Update:** [`server/app/service/users/profile.py`](server/app/service/users/profile.py)Add methods:

- `update_notification_preferences(user_id, paused, frequency)`
- `get_notification_preferences(user_id)`

### Notification Filter

**Update:** [`server/app/service/notification/telegram.py`](server/app/service/notification/telegram.py)Before sending notifications, check:

1. User has `notifications_paused == False`
2. Respect `notification_frequency` (queue for batch if daily/weekly)

---

## Gap 3: Skills Taxonomy (Priority 2)

### Skills Mapping

**New File:** [`server/app/static/skill_synonyms.py`](server/app/static/skill_synonyms.py)Create skill synonym mappings:

```python
SKILL_SYNONYMS = {
    "full_stack_development": ["full stack", "fullstack", "full-stack"],
    "blockchain": ["web3", "crypto", "smart contracts"],
    "ui_ux_design": ["ui/ux", "ux", "ui design", "user experience"],
    "artificial_intelligence": ["ai", "machine learning", "ml", "deep learning"],
    # ... etc for all 14 skills
}

SKILL_HIERARCHY = {
    "blockchain": {
        "children": ["solidity", "ethereum", "smart_contracts"],
        "weight": 1.0
    },
    "full_stack_development": {
        "children": ["frontend", "backend", "react", "node"],
        "weight": 1.0
    },
    # ... etc
}
```



### Matcher Update

**Update:** [`server/app/service/opportunity/matcher.py`](server/app/service/opportunity/matcher.py)Modify `_validate_and_normalize_skills()` method to:

1. Check synonyms for each skill
2. Map to canonical skill name
3. Use fuzzy matching (fuzzywuzzy library) with 80% threshold

**Update:** Change default `min_skill_overlap` from 1 to 2 (line 28)---

## Gap 4: Feedback Loop (Priority 2)

### Database Schema

**Migration:** (Same as Gap 1) Add to `user_opportunity_interaction`:

- `feedback_rating` (Integer, 1-5 stars, nullable)
- `feedback_reason` (String, nullable)
- `feedback_timestamp` (DateTime, nullable)

### Telegram Handler

**New File:** [`telegram-bot/app/handlers/feedback.py`](telegram-bot/app/handlers/feedback.py)Implement inline keyboard buttons for notifications:

- 👍 Helpful
- 👎 Not relevant
- 💾 Save for later

When clicked, stores feedback via backend API.

### Notification Format

**Update:** [`server/app/helpers/notification/enriched_message.py`](server/app/helpers/notification/enriched_message.py)Add match reasoning to notifications:

```javascript
🎯 Senior Python Engineer at Stripe

💰 $120,000 - $180,000
📍 Remote
⏰ Deadline: Jan 15, 2026

✨ Why this match:
★★★ Python (3/3 match strength)
★★ FastAPI (2/3 match strength)
★ PostgreSQL (1/3 match strength)

👉 [Apply Here](link)

[👍 Helpful] [👎 Not relevant] [💾 Save]
```



### Backend API

**New:** [`server/app/controllers/opportunity.py`](server/app/controllers/opportunity.py)Add endpoints:

- `POST /opportunities/{id}/feedback` - Submit feedback (thumbs up/down)
- `GET /opportunities/{id}/feedback` - Get feedback stats

### Ranking Adjustment

**Update:** [`server/app/service/opportunity/ranker.py`](server/app/service/opportunity/ranker.py)Add 7th ranking factor:

- **User Feedback Score (5%)** - Boost opportunities similar to ones user liked

Adjust weights:

- Skill Match: 38% → 36%
- Freshness: 14% → 13%
- User Feedback: 0% → 5%

---

## Gap 5: Cold Start Problem (Priority 3)

### Popular Opportunities Fallback

**New File:** [`server/app/service/opportunity/cold_start.py`](server/app/service/opportunity/cold_start.py)Create service to:

1. Detect new users (profile < 7 days old, < 3 skills)
2. Return trending opportunities (most viewed/clicked in past 7 days)
3. Add helpful guidance messages

### Ranker Update

**Update:** [`server/app/service/opportunity/data.py`](server/app/service/opportunity/data.py)In `get_opportunities_for_user()`:

1. Check if user is "cold start" (< 3 skills)
2. If yes, call cold_start service
3. Add onboarding guidance message

### Onboarding Prompts

**New File:** [`shared/messages/guidance.py`](shared/messages/guidance.py)Create guidance messages:

```python
PROFILE_INCOMPLETE = MessageSuite(
    messages=[
        Message(content="📊 Profile 40% complete\n\nAdd 2 more skills for better matches!\nGo to: {frontend_url}/settings"),
    ]
)

FIRST_MATCH = MessageSuite(
    messages=[
        Message(content="🎉 Your first match!\n\nThis opportunity matched because of: {matched_skills}\n\nThe more skills you add, the better your matches will be."),
    ]
)
```

---

## Implementation Order

### Phase 1: Database & Core Services (1-2 hours)

1. Create Alembic migration for new columns
2. Run migration: `alembic upgrade head`
3. Update UserProfileSchema to include new fields
4. Update API endpoints for preferences

### Phase 2: Message Suites & Handlers (1-2 hours)

5. Create message suites (onboarding, guidance)
6. Implement controls handler (/pause, /resume, etc.)
7. Update base handler for onboarding tracking
8. Test message flows

### Phase 3: Skills & Matching (2-3 hours)

9. Create skill synonyms mapping
10. Update matcher with fuzzy matching
11. Change min_skill_overlap to 2
12. Test matching improvements

### Phase 4: Feedback System (2-3 hours)

13. Create feedback handler with inline keyboards
14. Add feedback endpoints to API
15. Update notification format with match reasoning
16. Integrate feedback into ranking

### Phase 5: Cold Start (1-2 hours)

17. Implement cold start service
18. Add trending opportunities logic
19. Create guidance messages
20. Test new user experience

---

## Testing Checklist

After implementation:

- [ ] Migration runs successfully
- [ ] New users receive 4-message onboarding sequence
- [ ] `/pause` stops notifications
- [ ] `/resume` restarts notifications
- [ ] `/frequency` commands work
- [ ] Skill matching is more accurate (test with synonyms)
- [ ] Notifications show match reasoning
- [ ] Feedback buttons work (thumbs up/down)
- [ ] New users see trending opportunities
- [ ] Profile completion prompts appear

---

## Files to Create (9 new files)

1. `server/alembic/versions/TIMESTAMP_add_user_preferences.py`
2. `shared/messages/onboarding.py`
3. `shared/messages/guidance.py`
4. `telegram-bot/app/handlers/controls.py`
5. `telegram-bot/app/handlers/feedback.py`
6. `server/app/static/skill_synonyms.py`
7. `server/app/service/opportunity/cold_start.py`
8. `server/app/controllers/opportunity.py` (feedback endpoints)
9. `server/app/helpers/notification/enriched_message.py` (update existing)

## Files to Modify (7 existing files)

1. `server/app/models/repository/users_profile.py` (add columns)
2. `server/app/schemas/users_profile.py` (add fields)
3. `server/app/controllers/users_profile.py` (add preference endpoints)
4. `server/app/service/users/profile.py` (add preference methods)
5. `server/app/service/opportunity/matcher.py` (fuzzy matching + min_overlap)
6. `server/app/service/opportunity/ranker.py` (add feedback factor)
7. `server/app/service/opportunity/data.py` (cold start logic)
8. `telegram-bot/app/handlers/__init__.py` (register new routers)

---

## Success Metrics to Monitor

After deployment, track:

- **Day 7 Retention:** Target > 40% (currently unknown)
- **Notification Click Rate (NCR):** Target > 30%
- **Notification Mute Rate:** Target < 10%
- **Profile Completion Rate:** Target > 60% add 3+ skills
- **Feedback Submission Rate:** Target > 15% of notifications

---

## Rollback Plan

If issues arise:

1. **Database:** `alembic downgrade -1` removes new columns
2. **Notification spam:** Re-enable `/pause` universally via feature flag