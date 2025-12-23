#!/bin/bash
# AikidMonitor Startup Script

set -e

echo "========================================="
echo "  AikidMonitor - Daycare Safety System  "
echo "========================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Check if dependencies are installed
if [ ! -f "venv/bin/uvicorn" ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

# Create necessary directories
mkdir -p logs models output

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your settings"
fi

# Start the application
echo ""
echo "Starting AikidMonitor API server..."
echo "API will be available at: http://localhost:8000"
echo "API Documentation: http://localhost:8000/docs"
echo "Dashboard: Open web/dashboard.html in your browser"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
