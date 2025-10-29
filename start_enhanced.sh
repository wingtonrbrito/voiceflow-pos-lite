#!/bin/bash

# VoiceFlow POS Enhanced Startup Script
# Starts FastAPI, Redis, and Streamlit with the core overlapping stack

echo "🚀 Starting VoiceFlow POS (Enhanced with Core Stack)"
echo "=================================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install/update dependencies
echo -e "${BLUE}Installing dependencies...${NC}"
pip install -q -r requirements.txt

# Check if Redis is running
echo -e "${BLUE}Checking Redis...${NC}"
if ! redis-cli ping > /dev/null 2>&1; then
    echo -e "${YELLOW}Redis not running. Starting Redis...${NC}"
    if command -v redis-server > /dev/null 2>&1; then
        redis-server --daemonize yes
        echo -e "${GREEN}✓ Redis started${NC}"
    else
        echo -e "${YELLOW}⚠ Redis not installed. Install with: brew install redis (macOS) or apt-get install redis (Linux)${NC}"
        echo -e "${YELLOW}  Continuing without Redis (caching will be disabled)${NC}"
    fi
else
    echo -e "${GREEN}✓ Redis is running${NC}"
fi

# Initialize databases
echo -e "${BLUE}Initializing databases...${NC}"

# Initialize SQLite for transactions
if [ ! -f "voiceflow_pos.db" ]; then
    echo "  - Creating SQLite database..."
    python database/init_db.py
    echo -e "${GREEN}✓ SQLite initialized${NC}"
else
    echo -e "${GREEN}✓ SQLite exists${NC}"
fi

# Initialize ChromaDB for products
if [ ! -d "chroma_db" ]; then
    echo "  - Creating ChromaDB vector store..."
    python -c "
from database.chroma_store import initialize_product_store
store = initialize_product_store(sample_data=True)
print('ChromaDB initialized with sample products')
    "
    echo -e "${GREEN}✓ ChromaDB initialized${NC}"
else
    echo -e "${GREEN}✓ ChromaDB exists${NC}"
fi

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}   VoiceFlow POS is starting...${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Create temporary directory for PIDs
mkdir -p .tmp

# Start FastAPI backend
echo -e "${BLUE}Starting FastAPI backend...${NC}"
uvicorn api.main:app --host 0.0.0.0 --port 8000 > .tmp/api.log 2>&1 &
API_PID=$!
echo $API_PID > .tmp/api.pid
echo -e "${GREEN}✓ FastAPI started (PID: $API_PID)${NC}"

# Wait for API to be ready
echo -n "  Waiting for API to be ready..."
for i in {1..10}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e " ${GREEN}✓${NC}"
        break
    fi
    sleep 1
    echo -n "."
done

# Start Streamlit UI
echo -e "${BLUE}Starting Streamlit UI...${NC}"
streamlit run app.py > .tmp/streamlit.log 2>&1 &
STREAMLIT_PID=$!
echo $STREAMLIT_PID > .tmp/streamlit.pid
echo -e "${GREEN}✓ Streamlit started (PID: $STREAMLIT_PID)${NC}"

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}   🎉 VoiceFlow POS is running!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${BLUE}Access points:${NC}"
echo -e "  • Streamlit UI:    ${GREEN}http://localhost:8501${NC}"
echo -e "  • FastAPI:         ${GREEN}http://localhost:8000${NC}"
echo -e "  • API Docs:        ${GREEN}http://localhost:8000/docs${NC}"
echo -e "  • Redis:           ${GREEN}localhost:6379${NC}"
echo ""
echo -e "${BLUE}Core Stack Active:${NC}"
echo -e "  ✓ FastAPI        (REST API + WebSocket)"
echo -e "  ✓ ChromaDB       (Semantic product search)"
echo -e "  ✓ Redis          (Caching & sessions)"
echo -e "  ✓ LangGraph      (Multi-agent orchestration)"
echo -e "  ✓ Pydantic       (Data validation)"
echo ""
echo -e "${YELLOW}Test the API:${NC}"
echo -e "  curl http://localhost:8000/health"
echo ""
echo -e "${YELLOW}Test semantic search:${NC}"
echo -e "  curl -X POST http://localhost:8000/products/search \\"
echo -e "    -H 'Content-Type: application/json' \\"
echo -e "    -d '{\"query\": \"coffee drinks\", \"n_results\": 3}'"
echo ""
echo -e "${YELLOW}To stop all services:${NC}"
echo -e "  ./stop_services.sh"
echo ""
echo "Press Ctrl+C to view logs (services continue running in background)"
echo ""

# Follow logs
tail -f .tmp/api.log .tmp/streamlit.log