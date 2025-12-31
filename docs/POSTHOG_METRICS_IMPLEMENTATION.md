# PostHog Metrics Implementation Guide

**Status:** ✅ Implemented  
**Last Updated:** December 31, 2025

## Overview

This document describes the PostHog metrics tracking implementation for critical product metrics:
- **NCR (Notification Click Rate)** - % of notifications clicked
- **Day 7 Retention** - % of users still active after 7 days
- **TTFVN (Time to First Valuable Notification)** - Time until user gets first notification

## Implementation Details

### 1. Backend PostHog Client

**File:** `server/app/utils/posthog_client.py`

HTTP client for sending events to PostHog from the backend (Python/FastAPI).

**Configuration:**
```python
# Add to server/.env
POSTHOG_API_KEY=phc_your_api_key_here
POSTHOG_HOST=https://us.i.posthog.com  # Optional, defaults to us.i.posthog.com
```

**Key Functions:**
- `track_notification_sent()` - Track when notifications are sent
- `track_notification_clicked()` - Track notification clicks (NCR metric)
- `track_feedback()` - Track user feedback (helpful/not_relevant/saved)
- `track_user_signup()` - Track user signup for retention calculation
- `track_first_notification()` - Track TTFVN
- `track_onboarding_completed()` - Track onboarding completion

### 2. Events Tracked

#### Notification Events

**`notification_sent`**
- Triggered: When opportunity notification is sent to user
- Properties:
  - `opportunity_id` - Opportunity ID
  - `opportunity_type` - Type (job, grant, etc.)
  - `matched_skills` - List of matched skills
  - `matched_skills_count` - Number of matched skills
  - `telegram_username` - User's Telegram username
  - `channel` - "telegram"

**`notification_clicked`**
- Triggered: When user clicks "Know More" link in notification
- Properties:
  - `opportunity_id` - Opportunity ID
  - `source` - "telegram" or "web"

**`notification_feedback`**
- Triggered: When user provides feedback (👍/👎/💾)
- Properties:
  - `opportunity_id` - Opportunity ID
  - `feedback_type` - "helpful", "not_relevant", or "saved"
  - `rating` - Optional rating (1-5)

#### User Lifecycle Events

**`user_signed_up`**
- Triggered: When user completes onboarding
- Properties:
  - `email` - User email
  - `telegram_username` - Telegram username (if provided)
  - `invited_by_user_id` - Inviter's user ID (if invited)

**`onboarding_completed`**
- Triggered: When user completes onboarding form
- Properties:
  - `skills_count` - Number of skills added
  - `professional_status` - Professional status

**`first_notification_received`**
- Triggered: When user receives their first notification
- Properties:
  - `opportunity_id` - First opportunity ID
  - `days_since_signup` - Days since signup
  - `hours_since_signup` - Hours since signup

### 3. Click Tracking

**Endpoint:** `GET /opportunities/{opportunity_id}/click`

Tracks notification clicks and redirects to actual opportunity link.

**Query Parameters:**
- `telegram_username` (optional) - For Telegram users
- `user_id` (optional) - For authenticated users

**Flow:**
1. User clicks link in Telegram notification
2. Link points to `/opportunities/{id}/click?telegram_username={username}`
3. Backend tracks click in PostHog
4. Backend redirects to actual opportunity URL

### 4. Integration Points

#### Notification Sending
**File:** `server/app/service/scheduler/jobs/resource_hub.py`

Tracks `notification_sent` when notifications are queued.

#### Feedback Submission
**File:** `server/app/controllers/opportunity.py`

Tracks `notification_feedback` when users submit feedback.

#### User Onboarding
**File:** `server/app/controllers/users_profile.py`

Tracks `user_signed_up` and `onboarding_completed` when users complete onboarding.

#### Notification Links
**File:** `server/app/helpers/notification/enriched_message.py`

Notification links now use click tracking endpoint.

## PostHog Setup

### 1. Get API Key

1. Go to PostHog project settings
2. Navigate to "Project API Key"
3. Copy the key (starts with `phc_`)

### 2. Configure Backend

Add to `server/.env`:
```bash
POSTHOG_API_KEY=phc_your_key_here
POSTHOG_HOST=https://us.i.posthog.com  # Optional
```

### 3. Create Insights

#### NCR (Notification Click Rate)

**Formula:** `notification_clicked / notification_sent`

**Steps:**
1. Go to PostHog → Insights → New Insight
2. Select "Formula" type
3. Add events:
   - Event A: `notification_clicked` (count)
   - Event B: `notification_sent` (count)
4. Formula: `A / B * 100`
5. Save as "Notification Click Rate (NCR)"

**Target:** > 30%

#### Day 7 Retention

**Formula:** Users who signed up 7+ days ago AND are still active

**Steps:**
1. Go to PostHog → Insights → Retention
2. Starting event: `user_signed_up`
3. Returning event: `notification_clicked` OR `notification_sent`
4. Period: 7 days
5. Save as "Day 7 Retention"

**Target:** > 40%

#### TTFVN (Time to First Valuable Notification)

**Formula:** Average `hours_since_signup` from `first_notification_received`

**Steps:**
1. Go to PostHog → Insights → Trends
2. Event: `first_notification_received`
3. Y-axis: Average of `hours_since_signup`
4. Group by: Day
5. Save as "Time to First Valuable Notification"

**Target:** < 24 hours

### 4. Create Dashboard

1. Go to PostHog → Dashboards → New Dashboard
2. Name: "Product Metrics"
3. Add insights:
   - Notification Click Rate (NCR)
   - Day 7 Retention
   - TTFVN
   - Notification Sent (trend)
   - Notification Feedback (breakdown by type)

## Testing

### Development Mode

PostHog client logs events to console in development:
```
[PostHog] Would capture: notification_sent for user_123
```

### Production Mode

Events are sent to PostHog API. Check PostHog dashboard to verify events are being received.

### Manual Testing

1. **Test notification tracking:**
   - Send a test notification via Telegram bot
   - Check PostHog for `notification_sent` event

2. **Test click tracking:**
   - Click "Know More" link in notification
   - Verify redirect works
   - Check PostHog for `notification_clicked` event

3. **Test feedback:**
   - Click 👍/👎/💾 buttons in Telegram
   - Check PostHog for `notification_feedback` event

## Troubleshooting

### Events Not Appearing in PostHog

1. **Check API key:**
   ```bash
   # Verify env var is set
   echo $POSTHOG_API_KEY
   ```

2. **Check logs:**
   ```bash
   # Look for PostHog errors
   grep -i posthog server/logs/server.log
   ```

3. **Verify environment:**
   - PostHog only sends events in `production` mode
   - Development mode logs to console only

### Click Tracking Not Working

1. **Check backend URL:**
   - Verify `BACKEND_URL` env var is set correctly
   - Or update `enriched_message.py` to use correct URL

2. **Check endpoint:**
   ```bash
   # Test endpoint directly
   curl http://localhost:8000/opportunities/1/click?telegram_username=test
   ```

## Next Steps

1. ✅ **Implemented:** Basic event tracking
2. ⏳ **Pending:** Set up PostHog insights/dashboards
3. ⏳ **Pending:** Add alerting for low NCR/retention
4. ⏳ **Pending:** A/B test notification formats
5. ⏳ **Pending:** Track application rate (NAR)

## References

- [PostHog HTTP API Docs](https://posthog.com/docs/api/post-only-endpoints)
- [Product Strategy Doc](./PRODUCT_STRATEGY.md)
- [PostHog Setup Report](../platform/posthog-setup-report.md)

