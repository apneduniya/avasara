# Analytics Strategy & Implementation Guide

This document defines the comprehensive analytics strategy for Avasara, covering business metrics, SEO, product analytics, and performance monitoring.

---

## 🎯 High-Level Strategy

Avasara uses three specialized tools to ensure full visibility without redundant tracking:

1.  **Google Analytics 4 (GA4)**: Focuses on **Business & SEO**. Tracks organic traffic, keywords, and primary conversion events (signups).
2.  **PostHog**: Focuses on **Product & User Behavior**. Tracks feature adoption, user journeys, notification engagement (NCR), and retention.
3.  **Vercel Analytics**: Focuses on **Technical Performance**. Tracks Core Web Vitals (LCP, FID, CLS) and page load speeds.

---

## 📊 Business Metrics (GA4)

**Primary Events (Key Events):**
- `sign_up`: Triggered when a user completes waitlist or invite signup.
- `onboarding_complete`: Triggered when a user finishes the profile setup.
- `opportunity_view`: Tracks which opportunities are attracting organic traffic.
- `opportunity_click`: Tracks clicks from the platform to external opportunity links.

---

## 🔍 Product Metrics (PostHog)

### Core Product KPIs
- **NCR (Notification Click Rate)**: `notification_clicked / notification_sent`. Target: > 30%
- **Day 7 Retention**: % of users active 7 days after signup. Target: > 40%
- **TTFVN (Time to First Valuable Notification)**: Avg time from signup to first notification. Target: < 24 hours

### Events Tracked
- `notification_sent`: Tracked by the Notifier service.
- `notification_clicked`: Tracked via the click-tracking endpoint.
- `notification_feedback`: User ratings (👍/👎/💾).
- `user_signed_up`: Initial registration.
- `onboarding_completed`: Profile completion with skills data.
- `opportunity_search_performed`: Tracks user search queries and filter usage to identify content gaps and user intent. Properties: `query`, `source`, `filters`, `results_count`.
- `opportunity_search_empty`: Tracks when a search returns zero results to identify missing content. Properties: `query`, `filters`.
- `opportunity_shared`: Tracks which platform users use to share opportunities. Properties: `platform`, `opportunity_id`.
- `opportunity_external_redirect`: Tracks when a user clicks to leave the platform for an external opportunity. Properties: `opportunity_id`, `url`.

### Referral & Attribution Strategy
- **Referral Tracking**: Every share link includes a `ref` parameter containing the `userId` of the sharer.
- **Attribution**: PostHog automatically captures UTM parameters and the `ref` parameter from the URL.
- **Viral Loop**: By tracking `referred_by` in the `opportunity_shared` event, we can identify our most active community members.

---

## ⚡ Performance Monitoring (Vercel)

Tracks real-time performance metrics from actual user sessions:
- **LCP (Largest Contentful Paint)**: Loading performance.
- **FID (First Input Delay)**: Interactivity.
- **CLS (Cumulative Layout Shift)**: Visual stability.

---

## 🔧 Implementation Details

### Click Tracking Flow
1. Notification link: `GET /api/opportunities/{id}/click?telegram_username={username}`
2. Backend (API Service) captures `notification_clicked` event.
3. User is redirected to the actual opportunity URL.

### Event Naming Convention
- **GA4**: snake_case (e.g., `sign_up`)
- **PostHog**: snake_case (e.g., `opportunity_liked`)

---

## 📋 Integration Checklist
- [x] GA4 installed and conversion events configured.
- [x] PostHog integrated with backend event tracking.
- [x] Vercel Analytics auto-tracking enabled.
- [ ] Connect Search Console to GA4 for keyword insights.
- [ ] Configure PostHog dashboards for NCR and Retention.
