FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY scraper/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared and infra
COPY shared /shared
COPY infra /infra

# Install shared and infra as packages
RUN pip install -e /shared
RUN pip install -e /infra

# Copy scraper service
COPY scraper/app /app

ENV PYTHONPATH=/app:/:/shared:/infra
ENV PYTHONUNBUFFERED=1

CMD ["python", "main.py"]
