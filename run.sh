#!/bin/bash

# VoiceFlow POS Startup Script

echo "🎤 Starting VoiceFlow POS System..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install/update dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Initialize database if it doesn't exist
if [ ! -f "voiceflow_pos.db" ]; then
    echo "Initializing database with sample data..."
    python database/init_db.py
fi

# Start the application
echo "Starting Streamlit application..."
echo "----------------------------------------"
echo "VoiceFlow POS is starting at http://localhost:8501"
echo "Press Ctrl+C to stop the server"
echo "----------------------------------------"

streamlit run app.py