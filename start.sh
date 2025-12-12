#!/bin/bash

# Quick start script for ADK Task Management System

echo "🚀 Starting ADK Task Management System..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Check if dependencies are installed
if [ ! -f "venv/bin/uvicorn" ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Creating .env from template..."
    cp .env.template .env
    echo "⚠️  Please edit .env and add your GOOGLE_API_KEY"
    exit 1
fi

# Start the application
echo "Starting FastAPI server..."
uvicorn main:app --reload --host 0.0.0.0 --port 8000
