# Avasara Documentation

This folder contains all technical and strategic documentation for Avasara.

---

## 📖 Documentation Index

### **🎯 Product & Strategy**

#### **[PRODUCT_STRATEGY.md](./PRODUCT_STRATEGY.md)** ⭐ START HERE
**Comprehensive founder's guide covering:**
- Product-market fit analysis (60% complete)
- Critical gaps & immediate fixes
- 30-day growth roadmap
- Long-term vision (6-12 months)
- Revenue strategy
- Competitive moat
- Metrics that matter

**Read this if you're:**
- Planning next features
- Thinking about growth
- Wondering "what should I build next?"
- Evaluating product-market fit

---

### **🛠️ Technical Architecture**

#### **[PERSONALIZATION_SYSTEM.md](./PERSONALIZATION_SYSTEM.md)**
**Deep dive into the 6-factor ML ranking algorithm:**
- How opportunities are ranked for users
- Skill Match (38%), Freshness (14%), Deadline (14%), Quality (19%), Reward (10%), Logo (5%)
- Tuning weights and parameters
- API integration (`/api/opportunities/for-you`)
- Performance characteristics
- A/B testing recommendations

**Read this if you're:**
- Working on ranking improvements
- Debugging match quality
- Optimizing personalization
- Adding new ranking factors

---

#### **[MATCHER_VS_RANKER.md](./MATCHER_VS_RANKER.md)**
**Explains the difference between two core services:**
- **Matcher:** Opportunity → Users ("Who should we notify?")
- **Ranker:** User → Opportunities ("What should I show this user?")
- When to use which
- Real-world examples
- Algorithm differences

**Read this if you're:**
- Confused about matcher vs ranker
- Working on notifications
- Building admin tools
- Designing new features

---

### **🚀 Production & Operations**

#### **[DEPLOYMENT.md](./DEPLOYMENT.md)**
**Complete guide for deploying to Digital Ocean:**
- Architecture overview
- Docker build process
- Database/Redis/RabbitMQ setup
- Environment variables
- CI/CD with GitHub Actions
- Post-deployment checklist
- Scaling considerations
- Troubleshooting

**Read this if you're:**
- Deploying to production
- Setting up staging environment
- Troubleshooting deployment issues
- Scaling the infrastructure

---

#### **[PRODUCTION_LOGS_GUIDE.md](./PRODUCTION_LOGS_GUIDE.md)**
**How to read, interpret, and debug production logs:**
- Log formats and structure
- Finding specific issues
- Performance monitoring
- Error tracking
- Log aggregation

**Read this if you're:**
- Debugging production issues
- Monitoring system health
- Investigating errors
- Analyzing performance

---

### **⚡ Performance**

#### **[PERFORMANCE_OPTIMIZATIONS.md](./PERFORMANCE_OPTIMIZATIONS.md)**
**All implemented performance improvements:**
- Database indexes (10-100x faster queries)
- Parallel API pagination (4x faster)
- Connection pool optimization (2x capacity)
- Performance timing logs
- Migration checklist
- Metrics to monitor

**Status:** ✅ Implemented & Production-Ready

**Read this if you're:**
- Investigating slow queries
- Running migrations
- Monitoring performance
- Optimizing new features

---

### **🗄️ Database**

#### **[NEW_DATABASE_SETUP_GUIDE.md](./NEW_DATABASE_SETUP_GUIDE.md)**
**Setting up PostgreSQL from scratch:**
- Database creation
- User permissions
- Schema initialization
- Alembic migrations
- Backup/restore
- Troubleshooting

**Read this if you're:**
- Setting up local development
- Creating staging environment
- Restoring from backup
- Running migrations

---

### **📊 Monitoring**

#### **[MONITORING_SETUP.md](./MONITORING_SETUP.md)**
**Free Prometheus + Grafana monitoring:**
- Quick start guide
- Accessing dashboards (Grafana on :3001, Prometheus on :9091)
- Pre-configured metrics
- Creating custom dashboards
- Useful PromQL queries
- Troubleshooting

**Read this if you're:**
- Setting up monitoring
- Creating custom dashboards
- Investigating performance
- Tracking system metrics

---

## 🚦 Quick Start Guide

### **New to the project?**

1. **Start here:** [PRODUCT_STRATEGY.md](./PRODUCT_STRATEGY.md)
   - Understand the vision
   - See what's working and what's not
   - Know what to build next

2. **Then read:** [PERSONALIZATION_SYSTEM.md](./PERSONALIZATION_SYSTEM.md)
   - Core product feature
   - How matching works

3. **For deployment:** [DEPLOYMENT.md](./DEPLOYMENT.md)
   - Get it running in production

---

### **Working on a specific feature?**

**Improving match quality:**
→ [PERSONALIZATION_SYSTEM.md](./PERSONALIZATION_SYSTEM.md)  
→ [MATCHER_VS_RANKER.md](./MATCHER_VS_RANKER.md)

**Notifications not working:**
→ [PRODUCTION_LOGS_GUIDE.md](./PRODUCTION_LOGS_GUIDE.md)  
→ [DEPLOYMENT.md](./DEPLOYMENT.md)

**Performance issues:**
→ [PERFORMANCE_OPTIMIZATIONS.md](./PERFORMANCE_OPTIMIZATIONS.md)  
→ [PRODUCTION_LOGS_GUIDE.md](./PRODUCTION_LOGS_GUIDE.md)

**Setting up development:**
→ [NEW_DATABASE_SETUP_GUIDE.md](./NEW_DATABASE_SETUP_GUIDE.md)  
→ [MONITORING_SETUP.md](./MONITORING_SETUP.md)

---

## 📂 Document Status

| Document | Status | Last Updated |
|----------|--------|--------------|
| PRODUCT_STRATEGY.md | ✅ Current | Dec 31, 2025 |
| PERSONALIZATION_SYSTEM.md | ✅ Current | Production |
| MATCHER_VS_RANKER.md | ✅ Current | Production |
| DEPLOYMENT.md | ✅ Current | Production |
| PRODUCTION_LOGS_GUIDE.md | ✅ Current | Production |
| PERFORMANCE_OPTIMIZATIONS.md | ✅ Current | Dec 20, 2025 |
| NEW_DATABASE_SETUP_GUIDE.md | ✅ Current | Production |
| MONITORING_SETUP.md | ✅ Current | Production |

---

## 🔄 Recently Removed (Redundant/Outdated)

- ~~CACHE_REFRESH_SERVICE_ARCHITECTURE.md~~ - Empty file
- ~~FOR_YOU_OPTIMIZATION_SUMMARY.md~~ - Consolidated into PERFORMANCE_OPTIMIZATIONS.md
- ~~FOR_YOU_PERFORMANCE_OPTIMIZATION.md~~ - Consolidated into PERFORMANCE_OPTIMIZATIONS.md
- ~~NEXT_STEPS.md~~ - Outdated action items, replaced by PRODUCT_STRATEGY.md
- ~~COOKIE_CONSENT_IMPLEMENTATION.md~~ - Implementation guide, already implemented
- ~~POSTHOG_DEBUG.md~~ - Debug guide for issues already fixed
- ~~posthog-setup-report.md~~ - Setup report from wizard, PostHog already configured

---

## 💡 Contributing to Docs

When adding new documentation:

1. **Keep it practical** - Include code examples, not just theory
2. **Update this README** - Add your doc to the index
3. **Link between docs** - Reference related documentation
4. **Include dates** - When was this last updated?
5. **Mark status** - Is it current, outdated, or draft?

---

## 🎯 Key Decisions Documented

### **Product Decisions:**
- 6-factor ranking algorithm (PERSONALIZATION_SYSTEM.md)
- Matcher vs Ranker architecture (MATCHER_VS_RANKER.md)
- Onboarding flow design (PRODUCT_STRATEGY.md)
- Notification controls (PRODUCT_STRATEGY.md)

### **Technical Decisions:**
- Database indexes for performance (PERFORMANCE_OPTIMIZATIONS.md)
- Parallel API pagination (PERFORMANCE_OPTIMIZATIONS.md)
- Connection pool sizing (PERFORMANCE_OPTIMIZATIONS.md)
- Deployment architecture (DEPLOYMENT.md)

### **Operational Decisions:**
- Monitoring stack (Prometheus + Grafana) (MONITORING_SETUP.md)
- Log format and structure (PRODUCTION_LOGS_GUIDE.md)
- Migration strategy (NEW_DATABASE_SETUP_GUIDE.md)

---

**Questions about documentation? Check [PRODUCT_STRATEGY.md](./PRODUCT_STRATEGY.md) first - it's the founder's guide to everything.**

