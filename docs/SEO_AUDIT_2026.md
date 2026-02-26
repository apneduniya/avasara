# Avasara SEO Audit — February 2026

## Executive Summary

**Verdict: Your SEO setup is solid but incomplete.** You have a good technical base (metadata, structured data, dynamic sitemap, OG images), but several gaps are likely contributing to your **1% → 0.7–0.8% CTR decline**. Industry benchmarks: Position 1 ≈ 40% CTR, Position 10 ≈ 1.6%. Your CTR suggests you’re either ranking beyond position 10 or underperforming for your position.

---

## 1. CTR Context & Benchmarks

| Position | Avg CTR (2026) |
|---------|----------------|
| 1       | 39.8%          |
| 2       | 18.7%          |
| 5       | 5.1%           |
| 10      | 1.6%           |

**Your 1% CTR** is below position 10. Possible causes:
- Rankings mostly in positions 10+
- Titles/descriptions not compelling enough
- AI Overviews taking ~31% of clicks
- Weak differentiation vs competitors

---

## 2. What’s Working Well

| Area | Status | Notes |
|------|--------|-------|
| **Metadata** | ✅ | `constructMetaData`, canonical URLs, OG, Twitter cards |
| **Robots.txt** | ✅ | Blocks `/auth`, `/dashboard`, `/api/` |
| **Sitemap** | ✅ | Dynamic, includes all active opportunities |
| **Structured Data** | ✅ | JobPosting, Event, Grant, BreadcrumbList |
| **OG Images** | ✅ | Edge-rendered, dynamic per opportunity |
| **Slugs** | ✅ | Clean, keyword-rich URLs |
| **SR-only content** | ✅ | Uses `sr-only` (not `display:none`) for crawlable metadata |

---

## 3. Critical Gaps (High Impact)

### 3.1 No Programmatic Hub Pages

**Current:** Only individual opportunity pages (`/opportunities/[slug]`). No indexable listing or category pages.

**Missing:**
- `/opportunities` — main index
- `/opportunities/grants` — grants hub
- `/opportunities/jobs` — jobs hub  
- `/opportunities/hackathons` — hackathons hub
- `/opportunities/[skill]` — e.g. `/opportunities/solana`, `/opportunities/rust`

**Impact:** You’re not capturing queries like “solana grants 2026, “remote hackathons”, “web3 jobs”. Competitors with hub pages will outrank you for these.

**Action:** Add public, indexable hub pages with:
- Unique H1, meta title, meta description
- List of opportunities (SSR or ISR)
- Internal links to individual opportunities
- Optional: filters by type, skill, deadline

---

### 3.2 No FAQ Schema on Homepage

**Status:** ✅ **Fixed** — `FAQSchema` component added to homepage; `FAQPage` JSON-LD from `faqs.ts`.

---

### 3.3 Title/Description Optimization for CTR

**Status:** ✅ **Fixed** — Type-specific CTAs:
- **Jobs:** `[Title] at [Company] — [Reward] | Avasara` (or `— Remote` if no reward)
- **Grants:** `[Title] — Up to [Reward] | Avasara`
- **Hackathons/Events:** `[Title] — Deadline [Date] • [Reward] | Avasara`
- **Descriptions:** CTA added (“Apply now on Avasara”) when missing.

---

### 3.4 Sitemap Architecture

**Current:** ~8.6k URLs in a single sitemap (under 50k limit).

**Recommendation:** Split into:
- `sitemap-static.xml` — homepage, privacy, terms
- `sitemap-opportunities.xml` — opportunity pages (paginated if needed)
- `sitemap-index.xml` — index pointing to both

Benefits: clearer crawl budget, easier debugging in GSC.

---

## 4. Medium-Priority Improvements

### 4.1 `dateModified` in Structured Data

**Status:** ✅ **Fixed** — `dateModified` added to JobPosting schema when `opportunity.updated_at` exists.

### 4.2 Related Opportunities

**Current:** Opportunity pages are isolated. Deferred for later implementation.

### 4.3 Homepage Meta

**Current:** `Avasara - Let the opportunity find you` + generic description.

**Action:** Make title and description more keyword-rich and benefit-focused, e.g.:
- Title: `Avasara — Hackathons, Grants & Jobs in Your DMs | Real-Time Alerts`
- Description: Focus on “never miss”, “real-time”, “matched to your skills”.

---

## 5. Technical Checklist

| Item | Status |
|------|--------|
| Canonical URLs | ✅ |
| `metadataBase` | ✅ |
| `lang="en"` on `<html>` | ✅ |
| Mobile viewport | ✅ |
| Core Web Vitals | ⚠️ Not audited — Run [PageSpeed Insights](https://pagespeed.web.dev/) or [Lighthouse](https://developer.chrome.com/docs/lighthouse/) |
| `noindex` on auth/dashboard | ✅ (via robots.txt) |

---

## 6. Recommended Action Plan

### Phase 1 — Quick Wins (1–2 weeks) ✅ **Done**
1. ~~Add FAQ schema to homepage~~ ✅
2. ~~Refine opportunity page titles (remove emoji, test formats)~~ ✅
3. ~~Improve meta descriptions with CTAs~~ ✅

### Phase 2 — Programmatic SEO (2–4 weeks)
1. Add `/opportunities` index page
2. Add type hubs: `/opportunities/grants`, `/opportunities/jobs`, etc.
3. Add skill-based hubs if you have skill data
4. Add these to sitemap and internal links

### Phase 3 — Architecture (1 week)
1. Split sitemap into static + opportunities
2. ~~Add `dateModified` to JobPosting schema~~ ✅
3. Add Related Opportunities section (deferred)

---

## 7. CTR-Specific Tactics

1. **Differentiate in SERP:** Use unique angles (e.g. “Deadline: Mar 15”, “Up to $X”) — implemented in titles.
2. **Match intent:** For “grants for developers”, lead with developer-focused copy.
3. **ATOM framework:** Analyze top SERPs → Theorize angles → Optimize copy → Measure.
4. **AI Overviews:** Aim to be cited in AI Overviews; links there can get strong CTR.

---

## 8. Summary

Your technical SEO is in good shape. The main gaps are:

1. **No hub pages** — you’re missing a large chunk of programmatic SEO traffic.
2. **No FAQ schema** — missed rich results on the homepage.
3. **Title/description optimization** — likely holding back CTR for your current rankings.

Addressing these should help both rankings (via hub pages and internal linking) and CTR (via better titles and descriptions).
