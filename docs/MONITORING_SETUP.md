# Monitoring Dashboard Setup Guide

This guide explains how to access and use the free Prometheus + Grafana monitoring dashboard.

## 🚀 Quick Start

### 1. Start All Services

```bash
docker-compose up -d
```

This will start:
- Your application services (server, telegram-bot, traefik)
- **Prometheus** (metrics collection)
- **Grafana** (visualization dashboard)

### 2. Access the Dashboards

#### Grafana Dashboard (Main Interface)
- **URL**: http://localhost:3001
- **Username**: `admin`
- **Password**: `admin` (change this in production!)

#### Prometheus UI (Raw Metrics)
- **URL**: http://localhost:9091
- Use this to query raw metrics and verify data collection

#### Traefik Dashboard
- **URL**: http://localhost:8081
- Shows Traefik routing and service status

## 📊 What's Included

### Pre-configured Dashboards

1. **Avasara Application Metrics** (Auto-loaded)
   - HTTP request rates and durations
   - Error rates (4xx, 5xx)
   - Database connection pool status
   - RabbitMQ message processing
   - Cache hit rates
   - Key performance indicators

### Metrics Being Collected

#### Application Metrics (FastAPI Server)
- `http_requests_total` - Total HTTP requests
- `http_request_duration_seconds` - Request latency
- `http_errors_total` - Error counts
- `db_query_duration_seconds` - Database query performance
- `db_connections_active` - Active database connections
- `rabbitmq_messages_published_total` - Messages published
- `rabbitmq_messages_consumed_total` - Messages consumed
- `cache_hits_total` / `cache_misses_total` - Cache performance
- And many more business metrics!

#### Infrastructure Metrics (Traefik)
- Traefik request rates
- Service health
- Router status

## 🎨 Using Grafana

### First Login

1. Open http://localhost:3001
2. Login with `admin` / `admin`
3. You'll be prompted to change the password (optional for now)

### View Pre-configured Dashboard

1. Click **Dashboards** (left sidebar) → **Browse**
2. Find **"Avasara Application Metrics"**
3. Click to open and explore your metrics!

### Create Custom Dashboards

1. Click **+** → **Create Dashboard**
2. Click **Add visualization**
3. Select **Prometheus** as data source
4. Enter PromQL queries like:
   - `rate(http_requests_total[5m])` - Request rate
   - `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))` - p95 latency
   - `sum(db_connections_active)` - Total DB connections

### Useful PromQL Queries

```promql
# Request rate per endpoint
rate(http_requests_total[5m])

# Error rate
rate(http_errors_total[5m])

# p95 latency
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))

# Database connections
db_connections_active

# RabbitMQ throughput
rate(rabbitmq_messages_published_total[5m])

# Cache hit rate percentage
sum(rate(cache_hits_total[5m])) / (sum(rate(cache_hits_total[5m])) + sum(rate(cache_misses_total[5m]))) * 100
```

## 🔍 Verify Everything Works

### Check Prometheus is Scraping

1. Open http://localhost:9091
2. Go to **Status** → **Targets**
3. You should see:
   - ✅ `traefik` - UP
   - ✅ `avasara-server` - UP

### Check Metrics are Available

1. In Prometheus UI, go to **Graph**
2. Type: `http_requests_total`
3. Click **Execute**
4. You should see metrics data

### Generate Some Traffic

```bash
# Make some API requests to generate metrics
curl http://localhost:8000/status/health
curl http://localhost:8000/metrics

# Check Grafana dashboard - metrics should appear!
```

## 🛠️ Troubleshooting

### Prometheus can't reach services

- Check all services are on the `monitoring` network
- Verify service names match in `prometheus.yml`

### No metrics in Grafana

- Verify Prometheus is scraping (check Prometheus UI → Targets)
- Check metrics endpoint is accessible: `curl http://localhost:8000/metrics`
- Ensure `METRICS_ENABLED=true` in server environment

### Dashboard not showing

- Check Grafana logs: `docker logs avasara-grafana`
- Verify dashboard JSON is valid
- Try importing dashboard manually in Grafana UI

## 📝 Configuration Files

- `prometheus.yml` - Prometheus scrape configuration
- `grafana/provisioning/datasources/` - Auto-configured Prometheus datasource
- `grafana/dashboards/` - Pre-built dashboard JSON files
- `docker-compose.yml` - Service definitions

## 🔒 Security Notes

**For Production:**
1. Change Grafana admin password
2. Set up authentication/authorization
3. Use HTTPS/TLS
4. Restrict network access
5. Consider using environment variables for sensitive config

## 📚 Resources

- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [PromQL Guide](https://prometheus.io/docs/prometheus/latest/querying/basics/)

---

**All tools are 100% free and open-source!** 🎉

