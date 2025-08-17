#!/bin/bash

# Trashcan Detection System Startup Script

echo "Starting Trashcan Detection System..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/upgrade dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Test the system
echo "Running system tests..."
python test_system.py

if [ $? -eq 0 ]; then
    echo "Tests passed! Starting main system..."
    echo ""
    echo "Usage options:"
    echo "  - Press Ctrl+C to stop"
    echo "  - Run 'python main.py --help' for more options"
    echo ""
    
    # Start the main system
    python main.py
else
    echo "Tests failed! Please fix the issues before running the main system."
    exit 1
fi

