# VoiceFlow POS: Quick Start Guide

## 🚀 5-Minute Setup

### Prerequisites
```bash
# Install Redis (choose your OS)
brew install redis              # macOS
sudo apt-get install redis      # Ubuntu
# Or use Docker: docker run -d -p 6379:6379 redis

# Install Python dependencies
pip install -r requirements.txt
```

### Start Everything
```bash
# Option 1: Enhanced startup script (recommended)
./start_enhanced.sh

# Option 2: Docker Compose
docker-compose up --build

# Option 3: Manual
# Terminal 1: Redis
redis-server

# Terminal 2: FastAPI
uvicorn api.main:app --reload --port 8000

# Terminal 3: Streamlit
streamlit run app.py
```

### Access Points
- **Streamlit UI**: http://localhost:8501
- **FastAPI**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Redis**: localhost:6379

---

## 🧪 Test the Core Stack

### 1. Test FastAPI
```bash
# Health check
curl http://localhost:8000/health

# Expected output:
{
  "status": "healthy",
  "services": {
    "redis": "connected",
    "chromadb": "connected",
    "api": "running"
  }
}
```

### 2. Test ChromaDB Semantic Search
```bash
# Search for products
curl -X POST http://localhost:8000/products/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "coffee drinks",
    "n_results": 3
  }'

# Expected: Returns Espresso, Latte, Cappuccino
```

### 3. Test Redis Caching
```bash
# First call (cache miss - slower)
time curl http://localhost:8000/analytics/summary

# Second call (cache hit - faster)
time curl http://localhost:8000/analytics/summary
# Should be 50-100x faster
```

### 4. Test Voice Command (Multi-Agent)
```bash
curl -X POST http://localhost:8000/voice/command \
  -H "Content-Type: application/json" \
  -d '{
    "command": "sell 2 lattes to John",
    "session_id": "test123"
  }'

# Expected:
{
  "success": true,
  "intent": "sale",
  "confidence": 0.95,
  "response": "Sale completed. 2 Lattes sold to John",
  "transaction_id": "TXN-...",
  "processing_time_ms": 245
}
```

---

## 📊 Core Stack Verification

### Verify ChromaDB
```python
python3 << EOF
from database.chroma_store import ProductVectorStore
store = ProductVectorStore()
results = store.semantic_search("coffee", n_results=3)
print(f"✓ ChromaDB working: {len(results)} results found")
EOF
```

### Verify Redis
```python
python3 << EOF
from database.redis_cache import RedisCache
cache = RedisCache()
if cache.is_available():
    print("✓ Redis connected")
else:
    print("✗ Redis not available")
EOF
```

### Verify LangGraph
```bash
# Process a test command
curl -X POST http://localhost:8000/voice/command \
  -H "Content-Type: application/json" \
  -d '{"command": "check inventory for coffee"}'

# Should return inventory data via multi-agent workflow
```

---

## 🎯 Core Features Demo

### 1. Semantic Product Search (ChromaDB)
```bash
# Try these natural language queries:
curl -X POST http://localhost:8000/products/search \
  -H "Content-Type: application/json" \
  -d '{"query": "sweet treats", "n_results": 5}'

curl -X POST http://localhost:8000/products/search \
  -H "Content-Type: application/json" \
  -d '{"query": "cold refreshing drinks", "n_results": 5}'
```

### 2. Voice Commands (LangGraph)
```bash
# Sales command
curl -X POST http://localhost:8000/voice/command \
  -H "Content-Type: application/json" \
  -d '{"command": "sell 3 cookies"}'

# Inventory command
curl -X POST http://localhost:8000/voice/command \
  -H "Content-Type: application/json" \
  -d '{"command": "check inventory for latte"}'

# Analytics command
curl -X POST http://localhost:8000/voice/command \
  -H "Content-Type: application/json" \
  -d '{"command": "show todays sales"}'
```

### 3. Caching Performance (Redis)
```bash
# Measure cache performance
echo "First call (cache miss):"
time curl -s http://localhost:8000/analytics/summary > /dev/null

echo "Second call (cache hit):"
time curl -s http://localhost:8000/analytics/summary > /dev/null

# Cache hit should be 50-100x faster
```

### 4. WebSocket Real-time Updates
```python
# Install websocket client: pip install websockets
python3 << EOF
import asyncio
import websockets
import json

async def test_websocket():
    uri = "ws://localhost:8000/ws"
    async with websockets.connect(uri) as websocket:
        print("✓ WebSocket connected")
        # Listen for real-time updates
        message = await websocket.recv()
        print(f"Received: {message}")

asyncio.run(test_websocket())
EOF
```

---

## 🐛 Troubleshooting

### Redis Connection Error
```bash
# Check if Redis is running
redis-cli ping
# Expected: PONG

# Start Redis if not running
redis-server --daemonize yes
```

### ChromaDB Issues
```bash
# Reset ChromaDB collection
python3 << EOF
from database.chroma_store import ProductVectorStore
store = ProductVectorStore()
store.reset_collection()
print("✓ ChromaDB reset")
EOF

# Re-initialize with sample data
python database/init_db.py
```

### Port Already in Use
```bash
# Check what's using port 8000
lsof -ti:8000 | xargs kill -9

# Check what's using port 8501
lsof -ti:8501 | xargs kill -9
```

### Dependencies Missing
```bash
# Reinstall all dependencies
pip install --force-reinstall -r requirements.txt
```

---

## 📝 Useful Commands

### View API Documentation
```bash
# Interactive API docs
open http://localhost:8000/docs

# Alternative docs format
open http://localhost:8000/redoc
```

### Monitor Redis
```bash
# Monitor Redis commands in real-time
redis-cli monitor

# Check Redis stats
redis-cli info stats

# View all keys
redis-cli keys "*"

# Get cache hit rate
redis-cli info stats | grep keyspace
```

### Check Logs
```bash
# API logs
tail -f .tmp/api.log

# Streamlit logs
tail -f .tmp/streamlit.log

# Both together
tail -f .tmp/*.log
```

### Stop Services
```bash
# Stop all services
./stop_services.sh

# Or manually
kill $(cat .tmp/api.pid)
kill $(cat .tmp/streamlit.pid)
```

---

## 🎓 Learning Path

### Day 1: Understanding the Stack
1. Read `README_ENHANCED.md`
2. Review `TECH_STACK_MASTERY.md`
3. Start the system and explore UI
4. Test API endpoints via `/docs`

### Day 2: Deep Dive - ChromaDB
1. Review `database/chroma_store.py`
2. Test semantic search with various queries
3. Understand embedding generation
4. Try the semantic search examples above

### Day 3: Deep Dive - Redis
1. Review `database/redis_cache.py`
2. Monitor cache hits/misses
3. Test cache invalidation
4. Measure performance improvements

### Day 4: Deep Dive - LangGraph
1. Review `agents/orchestrator.py`
2. Understand agent workflow
3. Test different voice commands
4. Trace execution through agents

### Day 5: Integration & Practice
1. Process multiple voice commands
2. Monitor system behavior
3. Review logs and metrics
4. Practice interview explanations

---

## 🎯 Interview Preparation

### Quick Demo Script
```bash
# 1. Start system
./start_enhanced.sh

# 2. Show health check
curl http://localhost:8000/health

# 3. Demo semantic search
curl -X POST http://localhost:8000/products/search \
  -H "Content-Type: application/json" \
  -d '{"query": "hot coffee drinks", "n_results": 3}'

# 4. Demo voice command
curl -X POST http://localhost:8000/voice/command \
  -H "Content-Type: application/json" \
  -d '{"command": "sell 2 lattes to Alice"}'

# 5. Show caching performance
time curl -s http://localhost:8000/analytics/summary > /dev/null
time curl -s http://localhost:8000/analytics/summary > /dev/null

# 6. Show API docs
open http://localhost:8000/docs
```

### Key Talking Points
1. **FastAPI**: "Automatic OpenAPI docs, type safety, async support"
2. **ChromaDB**: "Semantic search enables natural language queries"
3. **Redis**: "Multi-level caching achieves 75% hit rate, 75x speedup"
4. **LangGraph**: "Declarative multi-agent orchestration with state management"
5. **Integration**: "All technologies work together seamlessly"

---

## 📚 Additional Resources

### Documentation
- `README_ENHANCED.md` - Complete system overview
- `TECH_STACK_MASTERY.md` - Deep dive into each technology
- `SKILLS_OVERLAP_SUMMARY.md` - Interview preparation guide

### Code References
- `api/main.py` - FastAPI implementation
- `database/chroma_store.py` - ChromaDB implementation
- `database/redis_cache.py` - Redis implementation
- `agents/orchestrator.py` - LangGraph implementation

---

**You're ready to go! Start with `./start_enhanced.sh` and explore the system.** 🚀