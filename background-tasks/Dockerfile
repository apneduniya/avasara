FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

COPY background-tasks/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shared /shared
COPY infra /infra
RUN pip install -e /shared
RUN pip install -e /infra

COPY background-tasks/app /app

ENV PYTHONPATH=/app:/:/shared:/infra
ENV PYTHONUNBUFFERED=1

CMD ["python", "main.py"]
