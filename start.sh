#!/bin/bash

# Sadify Audio Processor Backend Startup Script

echo "🎵 Starting Sadify Audio Processor Backend..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Check if pip is installed
if ! command -v pip &> /dev/null; then
    echo "❌ pip is not installed. Please install pip."
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Check if installation was successful
if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies. Please check the error messages above."
    exit 1
fi

# Start the server
echo "🚀 Starting FastAPI server on http://127.0.0.1:8000"
echo "📖 API documentation available at http://127.0.0.1:8000/docs"
echo "🛑 Press Ctrl+C to stop the server"

python run.py
