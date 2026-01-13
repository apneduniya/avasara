# Performance Optimizations

Avasara is optimized to handle thousands of opportunities and concurrent users with low latency.

## 🚀 Key Optimizations

### 1. Database Indexing
- **Impact**: 10-100x faster queries on the `opportunities` table.
- **Key Index**: `idx_opportunities_platform_lookup` prevents full table scans during scraping.

### 2. Parallel Processing (Scraper)
- **Impact**: 4x faster data fetching.
- **Implementation**: The scraper fetches pages from external APIs (like Karma or Superteam) in parallel batches using `asyncio.gather`.

### 3. Connection Pooling
- **Impact**: Increased stability under high load.
- **Implementation**: Database connections are pooled with a size of 10 and max overflow of 20 to handle bursts of activity across microservices.

### 4. Click Tracking Redirects
- **Impact**: Minimal latency for users clicking notifications.
- **Implementation**: Fast redirection via the API service while asynchronously logging the click event to PostHog.

---

## 📈 Monitoring Performance

Performance metrics are logged with the 📊 icon.
- **Scrape Duration**: Logged for every platform.
- **Rank Latency**: Logged per user-batch.
- **API Response Time**: Monitored via Traefik and Prometheus.

## 🛠 Troubleshooting Slow Queries

Use the PostgreSQL `EXPLAIN ANALYZE` command to identify missing indexes or slow scans.
Check `DATABASE.md` for existing index documentation.
