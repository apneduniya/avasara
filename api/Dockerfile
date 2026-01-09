FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared and infra
COPY shared /shared
COPY infra /infra

# Install shared and infra as packages
RUN pip install -e /shared
RUN pip install -e /infra

# Copy API service
COPY api/app /app

ENV PYTHONPATH=/app:/:/shared:/infra
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
