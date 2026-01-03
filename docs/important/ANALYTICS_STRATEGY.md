# Analytics Strategy & Responsibilities

**Last Updated:** January 2025  
**Purpose:** Define clear responsibilities for each analytics tool to avoid duplication and ensure proper tracking

---

## 🎯 Overview

Avasara uses **three analytics tools**, each with a specific purpose. This document defines what each tool is responsible for and what should NOT be tracked in each.

**The Three Analytics Tools:**
1. **Google Analytics 4 (GA4)** - SEO, Business Metrics, Conversions
2. **PostHog** - Product Analytics, User Behavior, Feature Usage
3. **Vercel Analytics** - Performance Monitoring, Core Web Vitals

---

## 📊 Google Analytics 4 (GA4) - Business & SEO Focus

### **Primary Responsibilities:**

#### 1. **SEO & Organic Traffic**
- Organic search traffic analysis
- Keyword performance
- Landing page performance
- Search Console integration
- Geographic traffic distribution
- Device/browser breakdowns
- Traffic sources (organic, direct, referral, social)

#### 2. **Business Conversions & KPIs**
- User signups (conversion event)
- Onboarding completion (conversion event)
- Opportunity applications/clicks (engagement metric)
- Revenue events (if applicable)
- Goal completions

#### 3. **Marketing & Acquisition**
- Campaign performance
- UTM parameter tracking
- Referral sources
- Social media traffic
- Email campaign tracking

#### 4. **User Engagement (High-Level)**
- Page views
- Session duration
- Bounce rate
- Pages per session
- User retention (cohorts)

### **What GA4 Should NOT Track:**
- ❌ Detailed user behavior flows (PostHog's job)
- ❌ Feature-specific interactions (PostHog's job)
- ❌ A/B test results (PostHog's job)
- ❌ Product-specific metrics (PostHog's job)
- ❌ Performance metrics (Vercel's job)

### **Key Events for GA4:**
See [GOOGLE_ANALYTICS_EVENTS.md](../GOOGLE_ANALYTICS_EVENTS.md) for complete event list.

**Summary:**
- `sign_up` - User completes waitlist/invite signup
- `onboarding_complete` - User finishes onboarding
- `opportunity_view` - User views an opportunity page
- `opportunity_click` - User clicks "Apply" or external link
- `search` - User searches for opportunities
- `page_view` - Automatic (default GA4 event)

---

## 🔍 PostHog - Product Analytics & User Behavior

### **Primary Responsibilities:**

#### 1. **Product Metrics**
- NCR (Notification Click Rate)
- Day 7 Retention
- TTFVN (Time to First Valuable Notification)
- Feature adoption rates
- User activation metrics

#### 2. **User Behavior & Journeys**
- User flows through the product
- Feature usage patterns
- Onboarding step completion
- Drop-off points in funnels
- User session recordings (if enabled)

#### 3. **Product-Specific Events**
- Notification interactions (sent, clicked, feedback)
- Opportunity interactions (view, like, dislike, save)
- Skill selection
- Professional status selection
- Delivery channel selection
- Invite code usage

#### 4. **A/B Testing & Feature Flags**
- Feature flag evaluations
- A/B test results
- Experiment tracking

### **What PostHog Should NOT Track:**
- ❌ SEO metrics (GA4's job)
- ❌ Organic traffic analysis (GA4's job)
- ❌ Performance metrics (Vercel's job)
- ❌ Marketing campaign tracking (GA4's job)

### **Key Events for PostHog:**
- `waitlist_signup_submitted`
- `invite_code_submitted`
- `onboarding_step_completed`
- `onboarding_completed`
- `opportunity_viewed`
- `opportunity_liked`
- `opportunity_disliked`
- `notification_sent`
- `notification_clicked`
- `notification_feedback`
- `user_signed_up`
- `first_notification_received`

**Full list:** See [POSTHOG_METRICS_IMPLEMENTATION.md](../POSTHOG_METRICS_IMPLEMENTATION.md)

---

## ⚡ Vercel Analytics - Performance Monitoring

### **Primary Responsibilities:**

#### 1. **Core Web Vitals**
- LCP (Largest Contentful Paint)
- FID (First Input Delay)
- CLS (Cumulative Layout Shift)
- TTFB (Time to First Byte)

#### 2. **Performance Metrics**
- Page load times
- Route performance
- Edge function performance
- API response times

#### 3. **Technical Monitoring**
- Error rates
- 404 errors
- Slow pages
- Geographic performance

### **What Vercel Analytics Should NOT Track:**
- ❌ User behavior (PostHog's job)
- ❌ Business conversions (GA4's job)
- ❌ SEO metrics (GA4's job)
- ❌ Product metrics (PostHog's job)

---

## 🎯 Decision Matrix: Which Tool to Use?

### **Track in Google Analytics 4 if:**
- ✅ You need SEO insights (organic traffic, keywords)
- ✅ You need business conversion metrics
- ✅ You need marketing campaign performance
- ✅ You need high-level user engagement metrics
- ✅ You need to integrate with Google Search Console
- ✅ You need to report to stakeholders/investors

### **Track in PostHog if:**
- ✅ You need product-specific metrics
- ✅ You need user behavior analysis
- ✅ You need feature adoption tracking
- ✅ You need funnel analysis
- ✅ You need A/B testing results
- ✅ You need detailed user journeys
- ✅ You need notification/product engagement metrics

### **Track in Vercel Analytics if:**
- ✅ You need performance monitoring
- ✅ You need Core Web Vitals tracking
- ✅ You need technical error tracking
- ✅ You need route-level performance

---

## 📋 Event Naming Conventions

### **Google Analytics 4:**
- Use snake_case: `sign_up`, `onboarding_complete`
- Keep names concise and business-focused
- Use GA4 recommended events when possible

### **PostHog:**
- Use snake_case: `waitlist_signup_submitted`
- Be descriptive: Include action + object
- Use consistent naming across frontend/backend

### **Vercel Analytics:**
- Automatic tracking (no manual events needed)
- Performance metrics are auto-captured

---

## 🔄 Integration Points

### **When Events Overlap:**

Some events might be tracked in multiple tools, but with different purposes:

**Example: `onboarding_complete`**
- **GA4:** Track as conversion event for business metrics
- **PostHog:** Track with detailed properties (skills_count, professional_status) for product analysis

**Example: `opportunity_view`**
- **GA4:** Track for SEO/engagement metrics
- **PostHog:** Track with user context for behavior analysis

**Rule of Thumb:** 
- If it's a **business KPI** → GA4
- If it's a **product metric** → PostHog
- If it's **performance-related** → Vercel

---

## 🚨 Common Mistakes to Avoid

### ❌ **Don't Duplicate Everything**
- Don't send every event to both GA4 and PostHog
- Each tool has a purpose - use them accordingly

### ❌ **Don't Track User Behavior in GA4**
- GA4 is for business metrics, not detailed user flows
- Use PostHog for "why did the user do X?"

### ❌ **Don't Track SEO Metrics in PostHog**
- PostHog doesn't integrate with Search Console
- Use GA4 for organic traffic analysis

### ❌ **Don't Track Performance in GA4/PostHog**
- Use Vercel Analytics for Core Web Vitals
- GA4/PostHog are not designed for performance monitoring

---

## 📈 Reporting Strategy

### **Weekly/Monthly Reports Should Include:**

**From Google Analytics:**
- Organic traffic growth
- Conversion rates (signup, onboarding)
- Top landing pages
- Traffic sources
- Geographic distribution

**From PostHog:**
- Product metrics (NCR, retention, TTFVN)
- Feature adoption
- User activation rates
- Funnel drop-offs

**From Vercel Analytics:**
- Core Web Vitals scores
- Performance trends
- Error rates
- Slow pages

---

## 🔧 Implementation Checklist

- [x] Google Analytics 4 installed and configured
- [x] PostHog installed and configured
- [x] Vercel Analytics installed and configured
- [x] Cookie consent implemented (respects user choice)
- [x] GA4 Phase 1 & 2 events implemented (see GOOGLE_ANALYTICS_EVENTS.md)
  - [x] sign_up, onboarding_complete, opportunity_view
  - [x] opportunity_click, view_item_list
  - [ ] search (pending search functionality)
- [ ] PostHog events implemented (see POSTHOG_METRICS_IMPLEMENTATION.md)
- [x] Vercel Analytics auto-tracking enabled
- [ ] Search Console connected to GA4
- [ ] Dashboards created in each tool

---

## 📚 Related Documentation

- [Google Analytics Events Guide](./GOOGLE_ANALYTICS_EVENTS.md)
- [PostHog Metrics Implementation](../POSTHOG_METRICS_IMPLEMENTATION.md)
- [SEO Audit Report](./SEO_AUDIT.md)
- [Product Strategy](./PRODUCT_STRATEGY.md)

---

## 💡 Key Takeaways

1. **Google Analytics = Business & SEO** - Track conversions, organic traffic, marketing
2. **PostHog = Product & Behavior** - Track user behavior, product metrics, features
3. **Vercel Analytics = Performance** - Track Core Web Vitals, technical metrics

**Remember:** Each tool is optimized for its purpose. Don't try to make one tool do everything - use the right tool for the right job.

---

**Questions?** Review this document before adding new events to ensure you're using the right analytics tool.

