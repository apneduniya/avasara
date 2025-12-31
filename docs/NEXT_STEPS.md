# Next Steps Guide

This document outlines what you need to do after the recent improvements to your FastAPI and Telegram bot implementation.

## ✅ What's Been Completed

All major improvements have been implemented:
- ✅ HMAC signature authentication for bot endpoints
- ✅ Global exception handler
- ✅ RabbitMQ message acknowledgment improvements
- ✅ Database dependency injection infrastructure
- ✅ Request ID tracking
- ✅ Standardized logging
- ✅ Rate limiting infrastructure
- ✅ RabbitMQ connection pooling
- ✅ Graceful shutdown
- ✅ Enhanced health checks
- ✅ Prometheus metrics
- ✅ Standardized error messages with error codes

## 🚀 Immediate Next Steps

### 1. Set Environment Variables

Add these new environment variables to your `.env` file or deployment configuration:

```bash
# Required: Bot Authentication
BOT_SECRET_KEY=your-secure-random-secret-key-here  # Generate a strong random key (32+ characters)

# Optional: Rate Limiting (for distributed deployments)
RATE_LIMIT_STORAGE_URL=redis://localhost:6379/0  # Only needed if using Redis for distributed rate limiting

# Optional: Logging Format
LOG_FORMAT=text  # Use "json" for production, "text" for development

# Optional: Metrics
METRICS_ENABLED=true  # Set to false to disable Prometheus metrics
```

**Generate BOT_SECRET_KEY:**
```bash
# Using Python
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Using OpenSSL
openssl rand -hex 32
```

### 2. Install New Dependencies

Make sure all new dependencies are installed:

```bash
# In server directory
cd server
pip install structlog slowapi prometheus-client

# Or if using uv
uv pip install structlog slowapi prometheus-client

# In telegram-bot directory
cd ../telegram-bot
pip install -r requirements.txt  # Make sure all dependencies are up to date
```

### 3. Test the Implementation

#### Test HMAC Authentication

1. **Start both services:**
   ```bash
   docker-compose up
   ```

2. **Test without signature (should fail):**
   ```bash
   curl -X PUT http://localhost:8000/users/update-telegram-chat-id \
     -H "Content-Type: application/json" \
     -d '{"telegram_username": "test_user", "chat_id": 123456}'
   ```
   Expected: `401 Unauthorized - Missing bot signature`

3. **Test with invalid signature (should fail):**
   ```bash
   curl -X PUT http://localhost:8000/users/update-telegram-chat-id \
     -H "Content-Type: application/json" \
     -H "X-Bot-Signature: invalid-signature" \
     -d '{"telegram_username": "test_user", "chat_id": 123456}'
   ```
   Expected: `401 Unauthorized - Invalid bot signature`

4. **Test rate limiting:**
   ```bash
   # Make 6 requests quickly (limit is 5 per minute)
   for i in {1..6}; do
     curl -X PUT http://localhost:8000/users/update-telegram-chat-id \
       -H "Content-Type: application/json" \
       -H "X-Bot-Signature: test" \
       -d '{"telegram_username": "test", "chat_id": 123}'
     echo ""
   done
   ```
   Expected: 6th request should return `429 Too Many Requests`

#### Test Health Checks

```bash
# Lightweight health check
curl http://localhost:8000/status/health

# Full status check
curl http://localhost:8000/status/

# Prometheus metrics
curl http://localhost:8000/metrics
```

#### Test Request ID Tracking

```bash
curl -v http://localhost:8000/status/health
# Check for X-Request-ID header in response
```

### 4. Verify Logging

Check that logs include request IDs:

```bash
# View server logs
docker logs avasara-server | tail -20

# View bot logs
docker logs avasara-telegram-bot | tail -20
```

You should see logs like:
```
[abc123-def456] INFO    Status check requested
```

### 5. Monitor Metrics

If you have Prometheus and Grafana set up:

1. **Configure Prometheus** to scrape `http://localhost:8000/metrics`
2. **Create dashboards** for:
   - Request rate and duration
   - Error rates (4xx, 5xx)
   - Database connection pool metrics
   - RabbitMQ message processing metrics

## 📋 Optional Improvements

### 1. Migrate Controllers to Dependency Injection

While the infrastructure is ready, you can gradually migrate controllers to use `Depends(get_db)`:

```python
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.repository.core.session import get_db

@router.get("/users")
async def get_users(db: AsyncSession = Depends(get_db)):
    # Use db session here
    result = await db.execute(select(User))
    return result.scalars().all()
```

**Benefits:**
- Better transaction management
- Automatic session cleanup
- Easier testing with dependency overrides

### 2. Add Rate Limiting to More Endpoints

Apply rate limit decorators to other endpoints:

```python
from app.core.rate_limit import public_rate_limit, authenticated_rate_limit

@router.get("/public-endpoint")
@public_rate_limit(requests=10, period=60)  # 10 requests per minute
async def public_endpoint():
    ...

@router.get("/protected-endpoint")
@authenticated_rate_limit(requests=60, period=60)  # 60 requests per minute
async def protected_endpoint():
    ...
```

### 3. Complete Structured Logging Migration

The infrastructure is ready. To fully migrate to JSON logging:

1. Set `LOG_FORMAT=json` in production
2. Update log calls to use structured logging:
   ```python
   logger.info("User created", extra={"user_id": user_id, "email": email})
   ```

### 4. Set Up Distributed Rate Limiting

If running multiple server instances:

1. Set up Redis
2. Configure `RATE_LIMIT_STORAGE_URL=redis://your-redis-host:6379/0`
3. Rate limits will be shared across all instances

### 5. Add More Prometheus Metrics

Extend `server/app/core/metrics.py` with custom metrics:

```python
# Example: Custom business metric
OPPORTUNITY_VIEWS = Counter(
    'opportunity_views_total',
    'Total opportunity views',
    ['opportunity_id', 'user_id']
)
```

## 🔍 Verification Checklist

- [ ] `BOT_SECRET_KEY` is set in both server and bot environments
- [ ] Both services start without errors
- [ ] `/status/health` returns 200 OK
- [ ] `/metrics` endpoint is accessible
- [ ] Logs include request IDs
- [ ] Bot can successfully call `/update-telegram-chat-id` with signature
- [ ] Rate limiting works (test with multiple rapid requests)
- [ ] Graceful shutdown works (test with `docker-compose down`)

## 🐛 Troubleshooting

### Bot signature verification fails
- **Check:** `BOT_SECRET_KEY` is the same in both server and bot configs
- **Check:** Bot is sending the signature in `X-Bot-Signature` header
- **Check:** Request body matches exactly (no extra whitespace)

### Rate limiting not working
- **Check:** `RATE_LIMIT_ENABLED=true` in config
- **Check:** Redis connection if using distributed rate limiting
- **Check:** Decorator is applied to the endpoint

### Metrics not appearing
- **Check:** `METRICS_ENABLED=true` in config
- **Check:** `/metrics` endpoint is accessible
- **Check:** Prometheus is scraping the correct endpoint

### Request IDs missing in logs
- **Check:** `RequestIDMiddleware` is added in `main.py`
- **Check:** Log format includes `%(request_id)s`

## 📚 Additional Resources

- [FastAPI Dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/)
- [Prometheus Metrics](https://prometheus.io/docs/concepts/metric_types/)
- [Rate Limiting Best Practices](https://cloud.google.com/architecture/rate-limiting-strategies-techniques)
- [Structured Logging Guide](https://www.structlog.org/en/stable/)

## 🎯 Production Deployment Checklist

Before deploying to production:

- [ ] Generate and securely store `BOT_SECRET_KEY`
- [ ] Set `ENVIRONMENT=production`
- [ ] Set `LOG_FORMAT=json` for structured logging
- [ ] Configure Redis for distributed rate limiting (if multi-instance)
- [ ] Set up Prometheus/Grafana for metrics monitoring
- [ ] Configure Sentry for error tracking (if enabled)
- [ ] Review and adjust rate limits based on expected traffic
- [ ] Test graceful shutdown under load
- [ ] Verify all health checks pass
- [ ] Monitor logs for any issues

---

**Need Help?** Check the code comments or review the implementation in:
- `server/app/core/bot_auth.py` - HMAC authentication
- `server/app/core/rate_limit.py` - Rate limiting
- `server/app/core/metrics.py` - Prometheus metrics
- `server/app/core/middleware.py` - Request ID tracking

