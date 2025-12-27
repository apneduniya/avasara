#!/bin/bash

# Build script for Docker images
# Usage: ./build-docker.sh [server|telegram-bot|all]

set -e

WORKSPACE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$WORKSPACE_ROOT"

build_server() {
    echo "🔨 Building server Docker image..."
    docker build \
        -t avasara-server:latest \
        -f server/Dockerfile \
        .
    echo "✅ Server image built successfully"
}

build_telegram_bot() {
    echo "🔨 Building telegram-bot Docker image..."
    docker build \
        -t avasara-telegram-bot:latest \
        -f telegram-bot/Dockerfile \
        .
    echo "✅ Telegram bot image built successfully"
}

build_all() {
    build_server
    build_telegram_bot
    echo ""
    echo "🎉 All images built successfully!"
    echo ""
    echo "Images:"
    docker images | grep avasara
}

case "${1:-all}" in
    server)
        build_server
        ;;
    telegram-bot)
        build_telegram_bot
        ;;
    all)
        build_all
        ;;
    *)
        echo "Usage: $0 [server|telegram-bot|all]"
        exit 1
        ;;
esac
