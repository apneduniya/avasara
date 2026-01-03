# Google Analytics 4 Events Guide

**Last Updated:** January 2025  
**Status:** Phase 1 & 2 implemented ✅  
**Purpose:** Define which events to track in Google Analytics 4 for business and SEO metrics

---

## 🎯 Philosophy

**Google Analytics 4 is for:**
- ✅ Business conversions and KPIs
- ✅ SEO and organic traffic analysis
- ✅ Marketing campaign performance
- ✅ High-level user engagement

**Google Analytics 4 is NOT for:**
- ❌ Detailed user behavior (use PostHog)
- ❌ Product feature usage (use PostHog)
- ❌ Performance metrics (use Vercel Analytics)

---

## 📊 Recommended Events

### **1. Conversion Events (Mark as Key Events)**

These are your primary business metrics. Mark them as "Key Events" in GA4.

#### `sign_up`
**When:** User completes waitlist signup or invite code submission  
**Purpose:** Track user acquisition  
**Properties:**
```javascript
{
  method: 'waitlist' | 'invite_code',
  source: 'organic' | 'direct' | 'referral' | 'social',
  page_location: window.location.href,
  page_title: document.title
}
```
**Implementation:**
```typescript
// In waitlist-form.tsx and invite-code-form.tsx
gtag('event', 'sign_up', {
  method: 'waitlist', // or 'invite_code'
  source: 'organic' // or get from UTM params
});
```

#### `onboarding_complete`
**When:** User successfully completes onboarding  
**Purpose:** Track activation rate  
**Properties:**
```javascript
{
  skills_count: number,
  professional_status: string,
  delivery_channel: 'telegram' | 'email',
  page_location: window.location.href
}
```
**Implementation:**
```typescript
// In onboarding-form.tsx after successful submission
gtag('event', 'onboarding_complete', {
  skills_count: selectedSkills.length,
  professional_status: professionalStatus,
  delivery_channel: selectedChannel
});
```

---

### **2. Engagement Events**

These track user engagement with opportunities (SEO-focused).

#### `opportunity_view`
**When:** User views an opportunity detail page  
**Purpose:** Track which opportunities get traffic (SEO metric)  
**Properties:**
```javascript
{
  opportunity_id: string,
  opportunity_type: 'bounty' | 'project' | 'grant' | 'event',
  opportunity_title: string,
  page_location: window.location.href,
  page_title: document.title
}
```
**Implementation:**
```typescript
// In opportunities/[slug]/page.tsx
useEffect(() => {
  if (opportunity) {
    gtag('event', 'opportunity_view', {
      opportunity_id: opportunity.id.toString(),
      opportunity_type: opportunity.type,
      opportunity_title: opportunity.title
    });
  }
}, [opportunity]);
```

#### `opportunity_click`
**When:** User clicks "Apply" or external link to opportunity  
**Purpose:** Track conversion from view to action  
**Properties:**
```javascript
{
  opportunity_id: string,
  opportunity_type: string,
  link_url: string,
  link_text: string
}
```
**Implementation:**
```typescript
// In opportunity card or detail page
const handleApplyClick = (opportunity) => {
  gtag('event', 'opportunity_click', {
    opportunity_id: opportunity.id.toString(),
    opportunity_type: opportunity.type,
    link_url: opportunity.url,
    link_text: 'Apply'
  });
  window.open(opportunity.url, '_blank');
};
```

#### `search`
**When:** User searches for opportunities  
**Purpose:** Track search behavior (SEO insight)  
**Properties:**
```javascript
{
  search_term: string,
  results_count: number,
  page_location: window.location.href
}
```
**Implementation:**
```typescript
// In search component
const handleSearch = (query: string) => {
  gtag('event', 'search', {
    search_term: query,
    results_count: results.length
  });
};
```

---

### **3. Navigation Events**

#### `page_view`
**Status:** ✅ Automatic (GA4 default event)  
**Purpose:** Track all page views  
**Note:** Already tracked by GA4 automatically, no implementation needed

#### `view_item_list`
**When:** User views the opportunities list/feed  
**Purpose:** Track list page engagement  
**Properties:**
```javascript
{
  item_list_id: 'opportunities_feed' | 'dashboard' | 'bounties' | 'projects' | 'grants' | 'events',
  item_list_name: string,
  items: Array<{
    item_id: string,
    item_name: string,
    item_category: string
  }>
}
```
**Implementation:**
```typescript
// In opportunities list component
useEffect(() => {
  gtag('event', 'view_item_list', {
    item_list_id: 'opportunities_feed',
    item_list_name: 'All Opportunities',
    items: opportunities.slice(0, 10).map(opp => ({
      item_id: opp.id.toString(),
      item_name: opp.title,
      item_category: opp.type
    }))
  });
}, [opportunities]);
```

---

### **4. User Engagement Events**

#### `session_start`
**Status:** ✅ Automatic (GA4 default event)  
**Purpose:** Track new sessions  
**Note:** Already tracked automatically

#### `user_engagement`
**Status:** ✅ Automatic (GA4 default event)  
**Purpose:** Track active user engagement  
**Note:** Already tracked automatically (fires when user is active for 10+ seconds)

---

## 🎯 Event Priority (Implementation Order)

### **Phase 1: Critical Business Events (Do First)**
1. ✅ `sign_up` - User acquisition
2. ✅ `onboarding_complete` - Activation
3. ✅ `opportunity_view` - Engagement

### **Phase 2: Engagement Events (Do Second)**
4. ✅ `opportunity_click` - Conversion tracking
5. ⏭️ `search` - User intent tracking (pending search functionality)
6. ✅ `view_item_list` - List engagement

### **Phase 3: Advanced Events (Do Later)**
7. ⏳ Custom events based on business needs
8. ⏳ Enhanced ecommerce events (if applicable)

---

## 🔧 Implementation Guide

### **Step 1: Set Up Event Tracking**

Create a utility file: `platform/lib/analytics.ts`

```typescript
// platform/lib/analytics.ts
declare global {
  interface Window {
    gtag?: (
      command: string,
      targetId: string | Date,
      config?: Record<string, any>
    ) => void;
  }
}

export function trackGA4Event(
  eventName: string,
  parameters?: Record<string, any>
) {
  if (typeof window !== 'undefined' && window.gtag) {
    window.gtag('event', eventName, parameters);
  }
}
```

### **Step 2: Mark Key Events in GA4**

1. Go to Google Analytics → Admin → Events
2. Find your conversion events (`sign_up`, `onboarding_complete`)
3. Click the star icon ⭐ to mark as "Key Event"
4. These will now appear in your conversion reports

### **Step 3: Create Custom Reports**

**Conversion Funnel:**
1. GA4 → Explore → Funnel Exploration
2. Steps:
   - `page_view` (Landing)
   - `sign_up` (Signup)
   - `onboarding_complete` (Activation)
   - `opportunity_view` (Engagement)

**Opportunity Performance:**
1. GA4 → Explore → Free Form
2. Dimensions: `opportunity_type`, `opportunity_id`
3. Metrics: `opportunity_view`, `opportunity_click`
4. Calculate CTR: `opportunity_click / opportunity_view`

---

## 📊 Expected Metrics

### **Conversion Rates:**
- **Signup Rate:** `sign_up / sessions` → Target: > 5%
- **Activation Rate:** `onboarding_complete / sign_up` → Target: > 60%
- **Engagement Rate:** `opportunity_view / sessions` → Target: > 40%

### **Opportunity Metrics:**
- **Click-Through Rate:** `opportunity_click / opportunity_view` → Target: > 30%
- **Top Opportunities:** Sort by `opportunity_view` count
- **Opportunity Types:** Compare `bounty` vs `project` vs `grant` vs `event`

---

## 🚨 Important Notes

### **1. Don't Duplicate PostHog Events**
- PostHog tracks: `waitlist_signup_submitted`, `onboarding_step_completed`
- GA4 tracks: `sign_up`, `onboarding_complete`
- These are similar but serve different purposes:
  - **PostHog:** Detailed product metrics (which step, how long, etc.)
  - **GA4:** Business conversion metrics (did they convert?)

### **2. Privacy & Consent**
- Only track events if user has granted analytics consent
- Use cookie consent system to conditionally load GA4
- See [Analytics Strategy](./ANALYTICS_STRATEGY.md) for details

### **3. Event Limits**
- GA4 free tier: 500 events per user per day
- Keep event names concise
- Use parameters for details, not event names

### **4. Testing**
- Use GA4 DebugView to test events in real-time
- Enable debug mode: Add `?debug_mode=true` to URL
- Or use GA4 DebugView extension

---

## 📈 Integration with Search Console

### **Connect GA4 to Search Console:**
1. GA4 → Admin → Search Console Links
2. Link your Search Console property
3. Now you can see:
   - Which keywords drive traffic
   - Which pages rank for which keywords
   - Click-through rates from search

### **Key Reports:**
- **Queries:** Top search queries bringing traffic
- **Pages:** Which opportunity pages get organic traffic
- **Countries:** Geographic distribution of organic traffic

---

## 🔄 Maintenance

### **Monthly Review:**
- Check conversion rates (are they improving?)
- Review top opportunities (which get most views?)
- Analyze search queries (what are users searching for?)
- Check opportunity CTR (are users clicking through?)

### **Quarterly Review:**
- Review event parameters (are they still relevant?)
- Check for unused events (remove if not needed)
- Update key events based on business priorities
- Review Search Console integration

---

## 📚 Related Documentation

- [Analytics Strategy](./ANALYTICS_STRATEGY.md) - Overview of all analytics tools
- [SEO Audit](./SEO_AUDIT.md) - SEO recommendations
- [PostHog Metrics](../POSTHOG_METRICS_IMPLEMENTATION.md) - Product analytics events

---

## ✅ Implementation Checklist

- [x] Create `analytics.ts` utility file
- [x] Implement `sign_up` event in waitlist/invite forms
- [x] Implement `onboarding_complete` event
- [x] Implement `opportunity_view` event
- [x] Implement `opportunity_click` event
- [ ] Implement `search` event (pending search functionality)
- [x] Implement `view_item_list` event
- [x] Mark key events in GA4 dashboard (manual step)
- [x] Create conversion funnel report (manual step)
- [x] Create opportunity performance report (manual step)
- [ ] Connect Search Console to GA4 (manual step)
- [ ] Test all events in DebugView (manual step)
- [x] Document event tracking in code comments

---

**Remember:** GA4 is for business metrics and SEO. Keep it focused on conversions and high-level engagement, not detailed user behavior.

