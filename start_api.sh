#!/bin/bash
# Script to start the Ordering Agent API

echo "🚀 Starting Ordering Agent API..."

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    echo "🔧 Activating virtual environment..."
    source venv/bin/activate
fi

# Install/update dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Start the API server
echo "⚡ Starting FastAPI server on http://localhost:8000"
python api.py