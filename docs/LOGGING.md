# Logging Standards & Guide

Avasara uses structured, icon-enhanced logging to make production debugging fast and intuitive.

## Log Format
Logs follow a structured format with pipe delimiters for easy parsing:
`[Icon] [Event Type] | [Key: Value] | [Key: Value] | [Context]`

**Example:**
`✅ LLM API Success | Model: gpt-4o | Duration: 2.45s | Tokens: 1234`

---

## Icon Reference

| Icon | Service / Meaning | Level |
|------|-------------------|-------|
| 🎯 | Service Initialization | INFO |
| 🤖 | AI/LLM Operations (Scraper) | INFO |
| 📊 | Ranking/Metrics (Ranker) | INFO |
| 📬 | Delivery/Alerts (Notifier) | INFO |
| 🌐 | External API / HTTP | INFO |
| ⏰ | Scheduling (Scraper) | INFO |
| ✅ | Operation Success | INFO |
| ⚠️ | Warning / Retry | WARNING |
| ❌ | Critical Failure | ERROR |
| ⏱️ | Wait / Rate Limit Cooldown | INFO |

---

## Monitoring via Logs

### Finding Errors Across Services
```bash
# Check all microservices for errors
grep "❌" /var/log/avasara/*.log
```

### Tracking Performance
```bash
# Monitor ranking durations
grep "📊" ranker.log | grep "Duration:"
```

### Rate Limit Monitoring
```bash
# Track LLM rate limit hits in Scraper
grep "⚠️" scraper.log | grep "Rate Limit"
```

---

## Best Practices
1. **Never Log PII**: Do not include emails or full names in logs. Use `user_id`.
2. **Include Context**: Always log the `correlation_id` for requests that span multiple microservices.
3. **Use Structured Data**: Prefer key-value pairs (`key: value`) over free-form text.
