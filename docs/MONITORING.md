# Monitoring & Observability

Avasara uses a combination of Prometheus, Grafana, and Sentry to monitor system health and performance.

## 1. Metrics (Prometheus + Grafana)

The microservices architecture exposes metrics via the `api` service.

### Accessing Dashboards
- **Grafana**: `http://localhost:3001` (Default in dev)
- **Prometheus**: `http://localhost:9091`

### Key Dashboards
- **Avasara Overview**: High-level view of request rates, error rates, and scraper success.
- **Microservices Health**: CPU/Memory usage per container (`api`, `scraper`, `ranker`, `notifier`).
- **Matching Efficiency**: Latency and accuracy of the ranking service.

---

## 2. Error Tracking (Sentry)

Sentry is integrated across all Python services.

### Configuration
Set the `SENTRY_DSN` in your environment variables to enable tracking.
- **Frontend Errors**: Captured via the Next.js Sentry integration.
- **Backend Errors**: Captured via the `infra/observability/sentry.py` adapter.

---

## 3. Distributed Tracing

We use **Correlation IDs** to trace requests as they move through:
`Client -> API -> RabbitMQ -> Ranker -> Notifier`

Check for `correlation_id` in logs to see the full path of an event.

---

## 4. Health Checks

Every service exposes a basic health status:
- **API**: `GET /api/status`
- **Scraper/Ranker/Notifier**: Internal health metrics reported to Prometheus.
