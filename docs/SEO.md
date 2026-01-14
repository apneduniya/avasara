# SEO Strategy & Audit

## 🎯 Executive Summary
Avasara's SEO is built on dynamic opportunity pages that capture long-tail search intent.

### ✅ Implemented Features:
1. **Dynamic Sitemap**: Automatically includes all active opportunities.
2. **Structured Data**: JSON-LD schemas for `JobPosting`, `Grant`, and `Event`.
3. **Dynamic OG Images**: Edge-rendered social preview images for better social CTR.
4. **Clean Slugs**: Readable, keyword-rich URLs (e.g., `/opportunities/python-developer-at-startup`).

---

## 🔍 Audit Recommendations

### Internal Linking
- **Current**: Opportunity pages are relatively isolated.
- **Goal**: Add a "Related Opportunities" section to every page to improve crawl depth and user engagement.

### Rich Snippets
Ensure `dateModified` is always present in structured data to signal freshness to Google.

---

## 🛠 Technical Implementation
- **Robots.txt**: Located at `/public/robots.txt`. Blocks auth/dashboard but allows all opportunity pages.
- **Canonical URLs**: Correctly set to prevent duplicate content issues.
- **SR-Only Content**: Using proper accessibility classes instead of `display: none` for crawlable metadata.
