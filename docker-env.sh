#!/bin/bash

# Docker environment management script for Avasara
# Usage: ./docker-env.sh [dev|prod|status|stop]

set -e

COMPOSE_FILE=""
ENV_NAME=""

case "$1" in
    "dev")
        COMPOSE_FILE="docker-compose.dev.yml"
        ENV_NAME="development"
        ;;
    "prod")
        COMPOSE_FILE="docker-compose.prod.yml"
        ENV_NAME="production"
        ;;
    "status")
        echo "=== Development Environment ==="
        docker-compose -f docker-compose.dev.yml ps
        echo ""
        echo "=== Production Environment ==="
        docker-compose -f docker-compose.prod.yml ps
        exit 0
        ;;
    "stop")
        echo "Stopping all environments..."
        docker-compose -f docker-compose.dev.yml down
        docker-compose -f docker-compose.prod.yml down
        exit 0
        ;;
    *)
        echo "Usage: $0 [dev|prod|status|stop]"
        echo ""
        echo "Commands:"
        echo "  dev    - Start development environment with local services"
        echo "  prod   - Start production environment with external services"
        echo "  status - Show status of all environments"
        echo "  stop   - Stop all environments"
        exit 1
        ;;
esac

echo "Starting $ENV_NAME environment..."

# Build and start services
docker-compose -f "$COMPOSE_FILE" up -d --build

echo ""
echo "=== $ENV_NAME Environment Status ==="
docker-compose -f "$COMPOSE_FILE" ps

echo ""
echo "=== Health Check ==="
docker-compose -f "$COMPOSE_FILE" exec api python -c "from infra.config import config; print('✅ Config loaded successfully')"

echo ""
echo "✅ $ENV_NAME environment is ready!"
echo "Use 'docker-compose -f $COMPOSE_FILE logs -f' to follow logs"