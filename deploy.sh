#!/bin/bash

# 🚀 Avasara Production Deployment Script
# This script handles the complete production deployment process

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
COMPOSE_FILE="docker-compose.prod.yml"
HEALTH_CHECK_URL="http://localhost:8000/"
TIMEOUT=300  # 5 minutes timeout

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

success() {
    echo -e "${GREEN}✅ $1${NC}"
}

error() {
    echo -e "${RED}❌ $1${NC}"
}

warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Pre-deployment checks
pre_deployment_checks() {
    log "Running pre-deployment checks..."

    # Check if docker is installed and running
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed"
        exit 1
    fi

    if ! docker info &> /dev/null; then
        error "Docker daemon is not running"
        exit 1
    fi

    # Check if docker-compose is available
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        error "Docker Compose is not available"
        exit 1
    fi

    # Check if .env file exists
    if [ ! -f ".env" ]; then
        error ".env file not found. Please create it from .env.example"
        exit 1
    fi

    # Check if compose file exists
    if [ ! -f "$COMPOSE_FILE" ]; then
        error "Docker Compose file '$COMPOSE_FILE' not found"
        exit 1
    fi

    success "Pre-deployment checks passed"
}

# Validate environment variables
validate_environment() {
    log "Validating environment configuration..."

    # Check critical environment variables
    required_vars=("DATABASE_URL" "REDIS_URL" "RABBITMQ_URL" "TELEGRAM_BOT_TOKEN")

    for var in "${required_vars[@]}"; do
        if ! grep -q "^${var}=" .env 2>/dev/null; then
            warning "Required environment variable '$var' not found in .env"
        fi
    done

    # Validate DATABASE_URL format
    if grep -q "^DATABASE_URL=" .env; then
        db_url=$(grep "^DATABASE_URL=" .env | cut -d'=' -f2-)
        if [[ ! $db_url =~ ^postgresql:// ]]; then
            warning "DATABASE_URL does not appear to be a valid PostgreSQL URL"
        fi
    fi

    success "Environment validation completed"
}

# Build Docker images
build_images() {
    log "Building Docker images..."

    if command -v docker-compose &> /dev/null; then
        docker-compose -f "$COMPOSE_FILE" build --parallel
    else
        docker compose -f "$COMPOSE_FILE" build --parallel
    fi

    success "Docker images built successfully"
}

# Deploy services
deploy_services() {
    log "Starting services..."

    if command -v docker-compose &> /dev/null; then
        docker-compose -f "$COMPOSE_FILE" up -d
    else
        docker compose -f "$COMPOSE_FILE" up -d
    fi

    success "Services started successfully"
}

# Wait for services to be healthy
wait_for_healthy() {
    log "Waiting for services to become healthy..."

    local start_time=$(date +%s)
    local elapsed=0

    while [ $elapsed -lt $TIMEOUT ]; do
        # Check if all services are running
        if command -v docker-compose &> /dev/null; then
            running_count=$(docker-compose -f "$COMPOSE_FILE" ps --format json | jq -r 'select(.State == "running") | .Name' 2>/dev/null | wc -l)
            total_count=$(docker-compose -f "$COMPOSE_FILE" ps --format json 2>/dev/null | wc -l)
        else
            running_count=$(docker compose -f "$COMPOSE_FILE" ps --format json | jq -r 'select(.State == "running") | .Name' 2>/dev/null | wc -l)
            total_count=$(docker compose -f "$COMPOSE_FILE" ps --format json 2>/dev/null | wc -l)
        fi

        if [ "$running_count" -eq "$total_count" ] && [ "$total_count" -gt 0 ]; then
            success "All services are running"
            return 0
        fi

        sleep 5
        elapsed=$(( $(date +%s) - start_time ))
        info "Waiting... ($elapsed/$TIMEOUT seconds elapsed)"
    done

    error "Timeout waiting for services to become healthy"
    return 1
}

# Verify deployment
verify_deployment() {
    log "Verifying deployment..."

    # Check service status
    echo ""
    info "Service Status:"
    if command -v docker-compose &> /dev/null; then
        docker-compose -f "$COMPOSE_FILE" ps
    else
        docker compose -f "$COMPOSE_FILE" ps
    fi

    echo ""
    info "API Health Check:"
    if curl -f --max-time 10 "$HEALTH_CHECK_URL" &>/dev/null; then
        success "API is responding"
        curl -s "$HEALTH_CHECK_URL" | jq . 2>/dev/null || curl -s "$HEALTH_CHECK_URL"
    else
        warning "API health check failed, but services may still be starting"
    fi

    echo ""
    info "Recent API Logs:"
    if command -v docker-compose &> /dev/null; then
        docker-compose -f "$COMPOSE_FILE" logs --tail=5 api 2>/dev/null || echo "No logs available yet"
    else
        docker compose -f "$COMPOSE_FILE" logs --tail=5 api 2>/dev/null || echo "No logs available yet"
    fi
}

# Post-deployment health check
post_deployment_check() {
    log "Running post-deployment health checks..."

    echo ""
    info "Testing service connectivity:"

    # Test Redis connection
    if command -v docker-compose &> /dev/null; then
        docker-compose -f "$COMPOSE_FILE" exec -T api python -c "
import asyncio
from infra.redis_client.client import test_redis_connection

async def test():
    result = await test_redis_connection()
    print(f'Redis: {\"✅ Connected\" if result else \"❌ Failed\"}')

asyncio.run(test())
" 2>/dev/null || warning "Could not test Redis connection"
    else
        docker compose -f "$COMPOSE_FILE" exec -T api python -c "
import asyncio
from infra.redis_client.client import test_redis_connection

async def test():
    result = await test_redis_connection()
    print(f'Redis: {\"✅ Connected\" if result else \"❌ Failed\"}')

asyncio.run(test())
" 2>/dev/null || warning "Could not test Redis connection"
    fi

    # Test database connection
    if command -v docker-compose &> /dev/null; then
        docker-compose -f "$COMPOSE_FILE" exec -T api python -c "
from infra.postgres import check_database_connection
import asyncio

async def test():
    result = await check_database_connection()
    print(f'Database: {\"✅ Connected\" if result else \"❌ Failed\"}')

asyncio.run(test())
" 2>/dev/null || warning "Could not test database connection"
    else
        docker compose -f "$COMPOSE_FILE" exec -T api python -c "
from infra.postgres import check_database_connection
import asyncio

async def test():
    result = await check_database_connection()
    print(f'Database: {\"✅ Connected\" if result else \"❌ Failed\"}')

asyncio.run(test())
" 2>/dev/null || warning "Could not test database connection"
    fi
}

# Main deployment function
main() {
    echo ""
    echo "🚀 AVASARA PRODUCTION DEPLOYMENT"
    echo "=================================="
    echo ""

    pre_deployment_checks
    validate_environment
    build_images
    deploy_services

    if wait_for_healthy; then
        verify_deployment
        post_deployment_check

        echo ""
        success "🎉 DEPLOYMENT COMPLETED SUCCESSFULLY!"
        echo ""
        info "Next steps:"
        echo "  • Monitor logs: docker-compose -f $COMPOSE_FILE logs -f"
        echo "  • Check resources: docker stats"
        echo "  • Health check: curl $HEALTH_CHECK_URL"
        echo "  • View dashboard: http://localhost:9090 (Traefik)"
        echo ""
    else
        error "Deployment failed - check logs above"
        exit 1
    fi
}

# Handle command line arguments
case "${1:-deploy}" in
    "deploy")
        main
        ;;
    "status")
        echo "Service Status:"
        if command -v docker-compose &> /dev/null; then
            docker-compose -f "$COMPOSE_FILE" ps
        else
            docker compose -f "$COMPOSE_FILE" ps
        fi
        ;;
    "logs")
        if command -v docker-compose &> /dev/null; then
            docker-compose -f "$COMPOSE_FILE" logs -f
        else
            docker compose -f "$COMPOSE_FILE" logs -f
        fi
        ;;
    "stop")
        log "Stopping all services..."
        if command -v docker-compose &> /dev/null; then
            docker-compose -f "$COMPOSE_FILE" down
        else
            docker compose -f "$COMPOSE_FILE" down
        fi
        success "Services stopped"
        ;;
    "restart")
        log "Restarting all services..."
        if command -v docker-compose &> /dev/null; then
            docker-compose -f "$COMPOSE_FILE" restart
        else
            docker compose -f "$COMPOSE_FILE" restart
        fi
        success "Services restarted"
        ;;
    "health")
        verify_deployment
        post_deployment_check
        ;;
    *)
        echo "Usage: $0 [deploy|status|logs|stop|restart|health]"
        echo ""
        echo "Commands:"
        echo "  deploy  - Full deployment (build, up, verify)"
        echo "  status  - Show service status"
        echo "  logs    - Follow service logs"
        echo "  stop    - Stop all services"
        echo "  restart - Restart all services"
        echo "  health  - Run health checks"
        exit 1
        ;;
esac