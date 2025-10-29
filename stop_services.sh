#!/bin/bash

# Stop all VoiceFlow POS services

echo "🛑 Stopping VoiceFlow POS services..."

# Kill FastAPI
if [ -f .tmp/api.pid ]; then
    API_PID=$(cat .tmp/api.pid)
    if kill -0 $API_PID 2>/dev/null; then
        kill $API_PID
        echo "✓ Stopped FastAPI (PID: $API_PID)"
    fi
    rm .tmp/api.pid
fi

# Kill Streamlit
if [ -f .tmp/streamlit.pid ]; then
    STREAMLIT_PID=$(cat .tmp/streamlit.pid)
    if kill -0 $STREAMLIT_PID 2>/dev/null; then
        kill $STREAMLIT_PID
        echo "✓ Stopped Streamlit (PID: $STREAMLIT_PID)"
    fi
    rm .tmp/streamlit.pid
fi

# Optionally stop Redis (only if we started it)
# redis-cli shutdown

echo "✓ All services stopped"