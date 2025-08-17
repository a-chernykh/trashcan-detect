#!/bin/bash
set -e

echo "🚀 Trashcan Detection System Starting..."
echo "📅 Current time: $(date)"
echo "🌍 Timezone: $TZ"

# Function to run detection
run_detection() {
    local mode=$1
    echo "🔍 Starting detection in $mode mode..."
    
    case $mode in
        "single")
            python3 main.py --single
            ;;
        "continuous")
            python3 main.py
            ;;
        "discovery")
            python3 main.py --force-discovery
            ;;
        "test")
            python3 main.py --test-sensors
            ;;
        "force-available")
            python3 main.py --force-available
            ;;
        *)
            echo "❌ Unknown mode: $mode"
            echo "Available modes: single, continuous, discovery, test, force-available"
            exit 1
            ;;
    esac
}

# Check if we're running in scheduled mode
if [ "$SCHEDULED_MODE" = "true" ]; then
    echo "⏰ Running in scheduled mode - executing single detection cycle"
    run_detection "single"
    exit 0
fi

# Check command line arguments
if [ $# -eq 0 ]; then
    echo "📋 No arguments provided, running in continuous mode"
    run_detection "continuous"
else
    # Run with provided arguments
    python3 main.py "$@"
fi
