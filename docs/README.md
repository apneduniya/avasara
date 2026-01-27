# Avasara Documentation Index

Welcome to the Avasara documentation. This folder contains all technical and strategic guides for the platform.

---

## 🎯 Product & Strategy

- **[STRATEGY.md](./STRATEGY.md)**: Product vision, 30-day roadmap, and core KPIs.
- **[SEO.md](./SEO.md)**: SEO strategy, structured data implementation, and audit findings.
- **[ANALYTICS.md](./ANALYTICS.md)**: Integrated strategy for GA4, PostHog, and Vercel Analytics.

---

## 🛠 Technical Architecture

- **[ARCHITECTURE.md](../ARCHITECTURE.md)**: High-level microservices design (root directory).
- **[RANKING_SYSTEM_IMPLEMENTATION.md](./RANKING_SYSTEM_IMPLEMENTATION.md)**: Complete implementation guide for the personalized ranking system.
- **[PERSONALIZATION.md](./PERSONALIZATION.md)**: Deep dive into the asynchronous ranking algorithm and event-driven architecture.
- **[STATE_MACHINE_DIAGRAMS.md](./STATE_MACHINE_DIAGRAMS.md)**: Visual representation of core system flows.
- **[MATCHER_VS_RANKER.md](./MATCHER_VS_RANKER.md)**: Comparison of discovery vs. matching logic.

---

## 🚀 Operations & Deployment

- **[DEPLOYMENT.md](./DEPLOYMENT.md)**: Guide for Digital Ocean deployment and microservices config.
- **[DATABASE.md](./DATABASE.md)**: Schema overview, migrations, and performance tuning (includes ranking system tables).
- **[LOGGING.md](./LOGGING.md)**: Standards for structured logging and icons.
- **[MONITORING.md](./MONITORING.md)**: Prometheus, Grafana, and Sentry setup.
- **[PERFORMANCE.md](./PERFORMANCE.md)**: Overview of implemented performance optimizations.

---

## 🚦 Quick Start for Developers

1.  **Understand the Vision**: Read [STRATEGY.md](./STRATEGY.md).
2.  **Ranking System**: Review [RANKING_SYSTEM_IMPLEMENTATION.md](./RANKING_SYSTEM_IMPLEMENTATION.md) for the core personalization engine.
3.  **Explore the System**: Check [STATE_MACHINE_DIAGRAMS.md](./STATE_MACHINE_DIAGRAMS.md).
4.  **Local Setup**: Follow [DATABASE.md](./DATABASE.md) for migrations.
5.  **Dev Standards**: Review [LOGGING.md](./LOGGING.md) before contributing code.

---

## 🔄 Recent Major Updates

**Personalized Ranking System (January 2026)**
- Complete redesign from synchronous to asynchronous ranking
- Database-backed persistence with `user_rank_snapshots` and `user_opportunity_rankings` tables
- Event-driven architecture with intelligent debouncing
- Multi-layered fallback strategy ensuring users always get results
- See [RANKING_SYSTEM_IMPLEMENTATION.md](./RANKING_SYSTEM_IMPLEMENTATION.md) for full details

---
*Last Updated: January 19, 2026*
