# Multi-stage build for production optimization
FROM python:3.12-slim as builder

# Set build arguments
ARG BUILDPLATFORM=linux/amd64
ARG TARGETPLATFORM=linux/amd64

# Set environment variables for build
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy and install Python dependencies
COPY telegram-bot/requirements.txt .
RUN pip install --upgrade pip && \
    pip install --user -r requirements.txt

# Production stage
FROM python:3.12-slim as production

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/home/appuser/.local/bin:$PATH"

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    curl \
    procps \
    gosu \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy Python packages from builder
COPY --from=builder --chown=appuser:appuser /root/.local /home/appuser/.local

# Copy shared package (from workspace root)
# Note: Build context should be workspace root, not telegram-bot directory
COPY --chown=appuser:appuser shared /shared

# Install shared module as a package
WORKDIR /shared
RUN pip install --user -e . 
WORKDIR /app

# Copy application code
# Copy telegram-bot contents to /app (not telegram-bot/ directory itself)
COPY --chown=appuser:appuser telegram-bot/ /app/

RUN mkdir -p /app/logs && chown -R appuser:appuser /app/logs

# Copy entrypoint script (as root so it can fix permissions)
COPY telegram-bot/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Keep as root for entrypoint to fix permissions, then switch to appuser
# USER appuser will be handled by entrypoint

# Health check (basic process check since telegram bot doesn't have HTTP endpoint)
HEALTHCHECK --interval=60s --timeout=10s --start-period=40s --retries=3 \
    CMD ps aux | grep -v grep | grep "python.*main.py" || exit 1

# Set entrypoint
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# Run the application
CMD ["python", "-m", "app.main"]
