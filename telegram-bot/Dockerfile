FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY telegram-bot/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared modules
COPY shared /shared
COPY infra /infra

# Install shared and infra as packages
RUN pip install -e /shared
RUN pip install -e /infra

# Copy application code
COPY telegram-bot /app

RUN mkdir -p /app/logs

# Set Python path
ENV PYTHONPATH=/app:/shared:/infra
ENV PYTHONUNBUFFERED=1

# Run the application
CMD ["python", "app/main.py"]
