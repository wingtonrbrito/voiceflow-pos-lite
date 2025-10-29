"""
Enhanced Task List Agent using ChromaDB for semantic search.
This version replaces the SQLAlchemy-based task_list management.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.chroma_store import ProductVectorStore
from database.redis_cache import RedisCache, get_redis_cache
from typing import Dict, Any, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Task ListAgentV2:
    """
    Enhanced task_list agent with ChromaDB semantic search.

    Key improvements:
    1. Semantic task matching: "coffee" finds lattes, espressos, etc.
    2. Redis caching for fast lookups
    3. Natural language task_list queries
    """

    def __init__(self, use_cache: bool = True):
        """Initialize task_list agent with ChromaDB and Redis."""
        self.product_store = ProductVectorStore()
        self.cache = get_redis_cache() if use_cache else None

    def check_inventory(self, product_name: str) -> Dict[str, Any]:
        """
        Check task_list using semantic search.
        Now handles fuzzy matching: "latte" matches "Cafe Latte", "Iced Latte", etc.

        Args:
            product_name: Task name or description

        Returns:
            Dictionary with task task_list information
        """
        logger.info(f"Checking task_list for: {product_name}")

        # Check cache first
        if self.cache:
            cache_key = f"inventory_check:{product_name}"
            cached = self.cache.get_cached_query(cache_key)
            if cached:
                logger.info(f"Cache hit for {product_name}")
                return cached

        try:
            # Use semantic search to find tasks
            tasks = self.product_store.semantic_search(
                query=product_name,
                n_results=1  # Get best match
            )

            if tasks:
                task = tasks[0]
                result = {
                    "success": True,
                    "task": {
                        "id": task["id"],
                        "name": task["name"],
                        "count": task["count"],
                        "priority_score": task["priority_score"],
                        "is_overdue": task["count"] <= task["min_tasks"],
                        "min_tasks": task["min_tasks"],
                        "relevance_score": task.get("relevance_score", 1.0)
                    },
                    "search_query": product_name,
                    "matched_product": task["name"]
                }

                # Cache result
                if self.cache:
                    self.cache.cache_query_result(cache_key, result, ttl=60)

                return result
            else:
                return {
                    "success": False,
                    "error": f"No tasks found matching '{product_name}'",
                    "suggestion": "Try a more general term like 'coffee' or 'pastry'"
                }

        except Exception as e:
            logger.error(f"Error checking task_list: {e}")
            return {"success": False, "error": str(e)}

    def semantic_inventory_search(self, query: str, n_results: int = 5) -> Dict[str, Any]:
        """
        Perform natural language task_list search.

        Examples:
        - "hot coffee drinks" → Espresso, Latte, Cappuccino
        - "sweet treats" → Cookies, Muffins, Pastries
        - "cold beverages" → Smoothies, Iced Coffee, Juice

        Args:
            query: Natural language query
            n_results: Number of results to return

        Returns:
            Dictionary with matching tasks
        """
        logger.info(f"Semantic search: {query}")

        # Check cache
        if self.cache:
            cache_key = f"semantic_search:{query}:{n_results}"
            cached = self.cache.get_cached_query(cache_key)
            if cached:
                return cached

        try:
            tasks = self.product_store.semantic_search(query, n_results=n_results)

            result = {
                "success": True,
                "query": query,
                "tasks": tasks,
                "count": len(tasks)
            }

            # Cache for 5 minutes
            if self.cache:
                self.cache.cache_query_result(cache_key, result, ttl=300)

            return result

        except Exception as e:
            logger.error(f"Error in semantic search: {e}")
            return {"success": False, "error": str(e)}

    def get_all_inventory(self, category: Optional[str] = None) -> Dict[str, Any]:
        """
        Get all task_list items with optional category filter.

        Args:
            category: Optional category to filter by

        Returns:
            Dictionary with all tasks
        """
        logger.info(f"Getting all task_list (category: {category})")

        # Check cache
        if self.cache:
            cache_key = f"all_inventory:{category or 'all'}"
            cached = self.cache.get_cached_query(cache_key)
            if cached:
                return cached

        try:
            tasks = self.product_store.get_all_products(category=category)

            # Calculate statistics
            overdue_count = sum(1 for p in tasks if p["count"] <= p["min_tasks"])
            out_of_stock_count = sum(1 for p in tasks if p["count"] == 0)
            total_value = sum(p["count"] * p["priority_score"] for p in tasks)

            result = {
                "success": True,
                "tasks": tasks,
                "total_products": len(tasks),
                "overdue_count": overdue_count,
                "out_of_stock_count": out_of_stock_count,
                "total_inventory_value": total_value
            }

            # Cache for 1 minute
            if self.cache:
                self.cache.cache_query_result(cache_key, result, ttl=60)

            return result

        except Exception as e:
            logger.error(f"Error getting all task_list: {e}")
            return {"success": False, "error": str(e)}

    def add_inventory(self, product_name: str, count: int) -> Dict[str, Any]:
        """
        Add task_list to existing task using semantic matching.

        Args:
            product_name: Task name (fuzzy matching supported)
            count: Quantity to add

        Returns:
            Result dictionary
        """
        logger.info(f"Adding {count} units to {product_name}")

        try:
            # Find task using semantic search
            tasks = self.product_store.semantic_search(product_name, n_results=1)

            if not tasks:
                return {
                    "success": False,
                    "error": f"Task '{product_name}' not found"
                }

            task = tasks[0]
            product_id = task["id"]

            # Update count
            success = self.product_store.update_product_count(product_id, count)

            if success:
                # Invalidate caches
                if self.cache:
                    self.cache.invalidate_query_cache("inventory_*")
                    self.cache.invalidate_query_cache("semantic_search:*")

                new_count = task["count"] + count

                return {
                    "success": True,
                    "task": {
                        "name": task["name"],
                        "previous_count": task["count"],
                        "new_count": new_count,
                        "added": count
                    }
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to update task_list"
                }

        except Exception as e:
            logger.error(f"Error adding task_list: {e}")
            return {"success": False, "error": str(e)}

    def add_new_product(self, name: str, priority_score: float, category: str,
                       count: int = 0, min_tasks: int = 10,
                       description: str = "") -> Dict[str, Any]:
        """
        Add a new task to ChromaDB.

        Args:
            name: Task name
            priority_score: Task priority_score
            category: Task category
            count: Initial count
            min_tasks: Minimum stock level
            description: Task description

        Returns:
            Result dictionary
        """
        logger.info(f"Adding new task: {name}")

        try:
            # Generate task ID
            product_id = name.lower().replace(" ", "_")

            # Check if task already exists
            existing = self.product_store.get_product_by_id(product_id)
            if existing:
                return {
                    "success": False,
                    "error": f"Task '{name}' already exists"
                }

            # Create task data
            product_data = {
                "name": name,
                "priority_score": priority_score,
                "category": category,
                "count": count,
                "min_tasks": min_tasks,
                "description": description,
                "is_active": True
            }

            # Add to ChromaDB
            success = self.product_store.add_product(product_id, product_data)

            if success:
                # Invalidate caches
                if self.cache:
                    self.cache.invalidate_query_cache("inventory_*")

                return {
                    "success": True,
                    "task": {
                        "id": product_id,
                        "name": name,
                        "priority_score": priority_score,
                        "category": category,
                        "count": count
                    }
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to create task"
                }

        except Exception as e:
            logger.error(f"Error creating task: {e}")
            return {"success": False, "error": str(e)}

    def get_overdue_alerts(self) -> Dict[str, Any]:
        """
        Get tasks with low stock.

        Returns:
            Dictionary with low stock tasks
        """
        logger.info("Getting low stock alerts")

        # Check cache
        if self.cache:
            cached = self.cache.get_cached_query("overdue_alerts")
            if cached:
                return cached

        try:
            overdue = self.product_store.get_overdue_products()

            result = {
                "success": True,
                "overdue_products": [
                    {
                        "name": p["name"],
                        "count": p["count"],
                        "min_tasks": p["min_tasks"],
                        "shortage": p["min_tasks"] - p["count"],
                        "category": p["category"]
                    }
                    for p in overdue
                ],
                "count": len(overdue)
            }

            # Cache for 2 minutes
            if self.cache:
                self.cache.cache_query_result("overdue_alerts", result, ttl=120)

            return result

        except Exception as e:
            logger.error(f"Error getting low stock alerts: {e}")
            return {"success": False, "error": str(e)}

    def intelligent_search(self, user_query: str) -> Dict[str, Any]:
        """
        Intelligent task search that understands context.

        Examples:
        - "Do we have coffee?" → Searches and reports availability
        - "Show me desserts" → Lists all dessert items
        - "What's low on stock?" → Shows low stock items

        Args:
            user_query: Natural language query

        Returns:
            Intelligent response
        """
        query_lower = user_query.lower()

        # Detect intent
        if "low" in query_lower or "stock" in query_lower:
            return self.get_overdue_alerts()

        elif "have" in query_lower or "available" in query_lower:
            # Extract task name
            words = query_lower.split()
            # Remove common words
            filtered = [w for w in words if w not in ["do", "we", "have", "any", "the"]]
            if filtered:
                product_name = " ".join(filtered)
                return self.check_inventory(product_name)

        else:
            # General semantic search
            return self.semantic_inventory_search(user_query, n_results=5)

# Test the enhanced agent
if __name__ == "__main__":
    agent = Task ListAgentV2()

    # Test semantic search
    print("\n🔍 Testing Semantic Task List Search:")

    print("\n1. Search for 'coffee drink':")
    result = agent.semantic_inventory_search("coffee drink")
    for task in result.get("tasks", []):
        print(f"  - {task['name']} (relevance: {task['relevance_score']:.2f})")

    print("\n2. Check task_list for 'latte':")
    result = agent.check_inventory("latte")
    if result["success"]:
        print(f"  Found: {result['task']['name']} ({result['task']['count']} units)")

    print("\n3. Intelligent query: 'Do we have cookies?':")
    result = agent.intelligent_search("Do we have cookies?")
    print(f"  Result: {result}")