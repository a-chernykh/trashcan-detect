#!/bin/bash

# Docker Scheduling Script for Trashcan Detection
# This script runs the detection system at 6 AM daily

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🕕 Running scheduled trashcan detection at $(date)"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running"
    exit 1
fi

# Check if the image exists
if ! docker image inspect trashcan-detection:latest > /dev/null 2>&1; then
    echo "❌ Docker image 'trashcan-detection:latest' not found"
    echo "Please build the image first: docker-compose build"
    exit 1
fi

# Run scheduled detection
echo "🔍 Starting scheduled detection..."
docker run --rm \
    --name trashcan-detection-scheduled-$(date +%Y%m%d-%H%M%S) \
    --env SCHEDULED_MODE=true \
    --env TZ=America/New_York \
    --volume "$SCRIPT_DIR/screenshots:/app/screenshots" \
    --volume "$SCRIPT_DIR/config.py:/app/config.py:ro" \
    --volume "$SCRIPT_DIR/logs:/app/logs" \
    --network trashcan-detect_trashcan-network \
    trashcan-detection:latest

echo "✅ Scheduled detection completed at $(date)"
