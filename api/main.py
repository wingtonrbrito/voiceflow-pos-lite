"""
FastAPI backend for VoiceFlow POS.
OVERLAPPING SKILL: FastAPI usage across all 4 projects.

This API runs alongside Streamlit and provides:
1. RESTful endpoints for programmatic access
2. WebSocket for real-time updates
3. Voice command processing API
4. Agent orchestration endpoints
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import sys
import os
from datetime import datetime
import asyncio
import json

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.chroma_store import ProductVectorStore
from database.redis_cache import RedisCache, get_redis_cache
from database.models import init_database, get_session
from database.operations import DatabaseOperations
from agents.orchestrator import VoiceFlowOrchestrator

# Initialize FastAPI app
app = FastAPI(
    title="VoiceFlow POS API",
    description="Voice-enabled Point of Sale System with Multi-Agent Orchestration",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===== Pydantic Models =====

class VoiceCommand(BaseModel):
    """Voice command request."""
    command: str = Field(..., description="Voice command text")
    session_id: Optional[str] = Field(None, description="Session identifier")

class VoiceCommandResponse(BaseModel):
    """Voice command response."""
    success: bool
    intent: str
    confidence: float
    response: str
    voice_feedback: Optional[str] = None
    transaction_id: Optional[str] = None
    processing_time_ms: Optional[int] = None

class Product(BaseModel):
    """Product model."""
    name: str
    category: str
    price: float
    quantity: int = 0
    min_stock: int = 10
    description: Optional[str] = None
    barcode: Optional[str] = None

class ProductUpdate(BaseModel):
    """Product update request."""
    quantity_change: int = Field(..., description="Amount to add/subtract from inventory")

class SaleRequest(BaseModel):
    """Sale creation request."""
    items: List[Dict[str, Any]] = Field(..., description="List of items with product name and quantity")
    customer_name: Optional[str] = None
    table_number: Optional[str] = None
    payment_method: str = "cash"

class SearchQuery(BaseModel):
    """Product search query."""
    query: str = Field(..., description="Search query")
    n_results: int = Field(5, description="Number of results")
    category_filter: Optional[str] = None

# ===== Dependencies =====

def get_product_store() -> ProductVectorStore:
    """Get ProductVectorStore dependency."""
    return ProductVectorStore()

def get_db_session():
    """Get database session dependency."""
    engine = init_database()
    session = get_session(engine)
    try:
        yield session
    finally:
        session.close()

def get_orchestrator(
    db_session = Depends(get_db_session),
    redis_cache: RedisCache = Depends(get_redis_cache)
) -> VoiceFlowOrchestrator:
    """Get orchestrator dependency."""
    return VoiceFlowOrchestrator(db_session=db_session, use_llm=True)

# ===== WebSocket Connection Manager =====

class ConnectionManager:
    """Manage WebSocket connections for real-time updates."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients."""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass  # Handle disconnected clients

manager = ConnectionManager()

# ===== Health & Status Endpoints =====

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "VoiceFlow POS API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check(redis_cache: RedisCache = Depends(get_redis_cache)):
    """Health check endpoint."""
    redis_status = "connected" if redis_cache.is_available() else "disconnected"

    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "redis": redis_status,
            "chromadb": "connected",  # Add actual check
            "api": "running"
        }
    }

@app.get("/stats")
async def get_stats(redis_cache: RedisCache = Depends(get_redis_cache)):
    """Get system statistics."""
    return {
        "redis": redis_cache.get_stats(),
        "timestamp": datetime.now().isoformat()
    }

# ===== Voice Command Endpoints =====

@app.post("/voice/command", response_model=VoiceCommandResponse)
async def process_voice_command(
    command: VoiceCommand,
    orchestrator: VoiceFlowOrchestrator = Depends(get_orchestrator),
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """
    Process a voice command through the multi-agent system.

    This endpoint showcases:
    - LangGraph orchestration
    - Redis caching
    - ChromaDB semantic search
    - FastAPI async handling
    """
    start_time = datetime.now()

    # Check cache for recent identical command
    cache_key = f"command:{command.command}"
    cached_result = redis_cache.get_cached_query(cache_key)

    if cached_result:
        cached_result["cached"] = True
        return cached_result

    # Process through orchestrator
    result = orchestrator.process_command(command.command)

    # Calculate processing time
    processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
    result["processing_time_ms"] = processing_time

    # Cache result (60 seconds TTL)
    redis_cache.cache_query_result(cache_key, result, ttl=60)

    # Add to voice history
    if command.session_id:
        redis_cache.add_voice_command(command.session_id, {
            "text": command.command,
            "result": result,
            "timestamp": datetime.now().isoformat()
        })

    # Increment counter
    redis_cache.increment_counter("total_voice_commands")

    # Broadcast to WebSocket clients
    await manager.broadcast({
        "type": "voice_command",
        "data": result
    })

    return VoiceCommandResponse(**result)

@app.get("/voice/history/{session_id}")
async def get_voice_history(
    session_id: str,
    limit: int = 10,
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """Get voice command history for a session."""
    history = redis_cache.get_voice_history(session_id, limit)
    return {
        "session_id": session_id,
        "commands": history,
        "count": len(history)
    }

# ===== Product Endpoints (ChromaDB) =====

@app.post("/products", status_code=201)
async def create_product(
    product: Product,
    store: ProductVectorStore = Depends(get_product_store),
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """Create a new product in ChromaDB."""
    product_dict = product.dict()
    product_id = product.name.lower().replace(" ", "_")

    success = store.add_product(product_id, product_dict)

    if success:
        # Invalidate inventory cache
        redis_cache.invalidate_query_cache("inventory_*")

        return {
            "success": True,
            "product_id": product_id,
            "message": f"Product '{product.name}' created successfully"
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to create product")

@app.post("/products/search")
async def search_products(
    query: SearchQuery,
    store: ProductVectorStore = Depends(get_product_store),
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """
    Semantic product search using ChromaDB.

    Examples:
    - "coffee drink" → matches Latte, Espresso, Americano
    - "sweet pastry" → matches Cookie, Muffin, Croissant
    """
    # Check cache
    cache_key = f"search:{query.query}:{query.n_results}"
    cached = redis_cache.get_cached_query(cache_key)
    if cached:
        return {"products": cached, "cached": True}

    # Perform semantic search
    products = store.semantic_search(
        query.query,
        n_results=query.n_results,
        category_filter=query.category_filter
    )

    # Cache results
    redis_cache.cache_query_result(cache_key, products, ttl=300)

    return {
        "query": query.query,
        "products": products,
        "count": len(products),
        "cached": False
    }

@app.get("/products")
async def get_all_products(
    category: Optional[str] = None,
    store: ProductVectorStore = Depends(get_product_store),
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """Get all products, optionally filtered by category."""
    cache_key = f"inventory_all:{category}"
    cached = redis_cache.get_cached_query(cache_key)

    if cached:
        return {"products": cached, "cached": True}

    products = store.get_all_products(category=category)
    redis_cache.cache_query_result(cache_key, products, ttl=60)

    return {
        "products": products,
        "count": len(products),
        "cached": False
    }

@app.get("/products/{product_id}")
async def get_product(
    product_id: str,
    store: ProductVectorStore = Depends(get_product_store)
):
    """Get a specific product by ID."""
    product = store.get_product_by_id(product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product

@app.patch("/products/{product_id}/quantity")
async def update_product_quantity(
    product_id: str,
    update: ProductUpdate,
    store: ProductVectorStore = Depends(get_product_store),
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """Update product quantity."""
    success = store.update_product_quantity(product_id, update.quantity_change)

    if success:
        # Invalidate cache
        redis_cache.invalidate_query_cache("inventory_*")

        return {
            "success": True,
            "product_id": product_id,
            "quantity_change": update.quantity_change
        }
    else:
        raise HTTPException(status_code=404, detail="Product not found")

@app.get("/products/low-stock/alerts")
async def get_low_stock_alerts(
    store: ProductVectorStore = Depends(get_product_store)
):
    """Get products with low stock."""
    products = store.get_low_stock_products()

    return {
        "low_stock_products": products,
        "count": len(products),
        "alert_level": "high" if len(products) > 5 else "medium" if len(products) > 0 else "none"
    }

# ===== Sales Endpoints =====

@app.post("/sales", status_code=201)
async def create_sale(
    sale: SaleRequest,
    db_session = Depends(get_db_session),
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """Create a new sale."""
    db_ops = DatabaseOperations(db_session)

    try:
        result = db_ops.create_sale(
            items=sale.items,
            customer_name=sale.customer_name,
            table_number=sale.table_number,
            payment_method=sale.payment_method
        )

        # Invalidate caches
        redis_cache.invalidate_query_cache("sales_*")
        redis_cache.invalidate_query_cache("inventory_*")

        # Increment counter
        redis_cache.increment_counter("total_sales")

        # Broadcast to WebSocket
        await manager.broadcast({
            "type": "new_sale",
            "data": {
                "transaction_id": result.transaction_id,
                "total": result.total_amount
            }
        })

        return {
            "success": True,
            "transaction_id": result.transaction_id,
            "total_amount": result.total_amount,
            "items_count": len(result.items)
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sales/today")
async def get_today_sales(
    db_session = Depends(get_db_session),
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """Get today's sales."""
    cache_key = "sales_today"
    cached = redis_cache.get_cached_query(cache_key)

    if cached:
        return {"sales": cached, "cached": True}

    db_ops = DatabaseOperations(db_session)
    sales = db_ops.get_today_sales()

    sales_data = [
        {
            "transaction_id": s.transaction_id,
            "customer": s.customer_name or "Walk-in",
            "total": s.total_amount,
            "items_count": len(s.items),
            "created_at": s.created_at.isoformat()
        }
        for s in sales
    ]

    redis_cache.cache_query_result(cache_key, sales_data, ttl=60)

    return {
        "sales": sales_data,
        "count": len(sales_data),
        "cached": False
    }

# ===== WebSocket Endpoint =====

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time updates.

    Clients receive:
    - New sales notifications
    - Voice command results
    - Inventory alerts
    """
    await manager.connect(websocket)

    try:
        while True:
            # Keep connection alive and listen for client messages
            data = await websocket.receive_text()
            # Echo back or process client messages
            await websocket.send_json({
                "type": "ack",
                "message": "Message received"
            })

    except WebSocketDisconnect:
        manager.disconnect(websocket)

# ===== Analytics Endpoints =====

@app.get("/analytics/summary")
async def get_analytics_summary(
    db_session = Depends(get_db_session),
    redis_cache: RedisCache = Depends(get_redis_cache)
):
    """Get analytics summary."""
    from agents.report_agent import ReportAgent

    cache_key = "analytics_summary"
    cached = redis_cache.get_cached_query(cache_key)

    if cached:
        return {"data": cached, "cached": True}

    report_agent = ReportAgent(db_session)

    summary = {
        "daily": report_agent.get_daily_summary(),
        "revenue": report_agent.get_revenue_summary(days=7),
        "top_products": report_agent.get_top_products(limit=5),
        "inventory": report_agent.get_inventory_report()
    }

    redis_cache.cache_query_result(cache_key, summary, ttl=120)

    return {"data": summary, "cached": False}

# Run with: uvicorn api.main:app --reload --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)