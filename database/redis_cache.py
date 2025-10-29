"""Redis caching layer for session state and performance optimization."""

import redis
import json
import logging
from typing import Any, Optional, Dict, List
from datetime import timedelta
import pickle

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RedisCache:
    """
    Redis-based caching for POS system.
    OVERLAPPING SKILL: Redis usage across all 4 projects.

    Use Cases:
    1. Agent state caching (LangGraph state)
    2. Voice command history
    3. Session management
    4. Query result caching
    5. Inventory snapshots
    """

    def __init__(self, host: str = "localhost", port: int = 6379,
                 db: int = 0, password: Optional[str] = None):
        """
        Initialize Redis connection.

        Args:
            host: Redis host
            port: Redis port
            db: Database number
            password: Optional password
        """
        try:
            self.client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=False  # We'll handle encoding
            )
            # Test connection
            self.client.ping()
            logger.info(f"Connected to Redis at {host}:{port}")
        except redis.ConnectionError as e:
            logger.warning(f"Redis connection failed: {e}. Running without cache.")
            self.client = None

    def is_available(self) -> bool:
        """Check if Redis is available."""
        return self.client is not None

    # ===== Session Management =====

    def create_session(self, session_id: str, user_data: Dict[str, Any],
                      ttl: int = 3600) -> bool:
        """
        Create a user session.

        Args:
            session_id: Unique session identifier
            user_data: Session data
            ttl: Time to live in seconds (default 1 hour)

        Returns:
            Success status
        """
        if not self.client:
            return False

        try:
            key = f"session:{session_id}"
            self.client.setex(
                key,
                ttl,
                json.dumps(user_data)
            )
            logger.info(f"Created session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            return False

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data."""
        if not self.client:
            return None

        try:
            key = f"session:{session_id}"
            data = self.client.get(key)
            if data:
                return json.loads(data)
        except Exception as e:
            logger.error(f"Error getting session: {e}")
        return None

    def update_session(self, session_id: str, updates: Dict[str, Any]) -> bool:
        """Update session data."""
        session = self.get_session(session_id)
        if session:
            session.update(updates)
            return self.create_session(session_id, session)
        return False

    def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        if not self.client:
            return False

        try:
            key = f"session:{session_id}"
            self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Error deleting session: {e}")
            return False

    # ===== Voice Command History =====

    def add_voice_command(self, session_id: str, command: Dict[str, Any],
                         max_history: int = 100) -> bool:
        """
        Add voice command to history.

        Args:
            session_id: Session ID
            command: Command data (text, intent, result, etc.)
            max_history: Maximum commands to keep

        Returns:
            Success status
        """
        if not self.client:
            return False

        try:
            key = f"voice_history:{session_id}"
            # Add to list (newest first)
            self.client.lpush(key, json.dumps(command))
            # Trim to max length
            self.client.ltrim(key, 0, max_history - 1)
            # Set expiry (24 hours)
            self.client.expire(key, 86400)
            return True
        except Exception as e:
            logger.error(f"Error adding voice command: {e}")
            return False

    def get_voice_history(self, session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get voice command history."""
        if not self.client:
            return []

        try:
            key = f"voice_history:{session_id}"
            history = self.client.lrange(key, 0, limit - 1)
            return [json.loads(cmd) for cmd in history]
        except Exception as e:
            logger.error(f"Error getting voice history: {e}")
            return []

    # ===== Agent State Caching =====

    def cache_agent_state(self, state_id: str, state_data: Any,
                         ttl: int = 300) -> bool:
        """
        Cache LangGraph agent state.

        Args:
            state_id: State identifier
            state_data: State to cache (will be pickled)
            ttl: Time to live in seconds (default 5 minutes)

        Returns:
            Success status
        """
        if not self.client:
            return False

        try:
            key = f"agent_state:{state_id}"
            # Use pickle for complex objects
            serialized = pickle.dumps(state_data)
            self.client.setex(key, ttl, serialized)
            logger.debug(f"Cached agent state: {state_id}")
            return True
        except Exception as e:
            logger.error(f"Error caching agent state: {e}")
            return False

    def get_agent_state(self, state_id: str) -> Optional[Any]:
        """Get cached agent state."""
        if not self.client:
            return None

        try:
            key = f"agent_state:{state_id}"
            data = self.client.get(key)
            if data:
                return pickle.loads(data)
        except Exception as e:
            logger.error(f"Error getting agent state: {e}")
        return None

    # ===== Query Result Caching =====

    def cache_query_result(self, query: str, result: Any,
                          ttl: int = 600) -> bool:
        """
        Cache expensive query results.

        Args:
            query: Query key (e.g., "inventory_all", "sales_today")
            result: Query result
            ttl: Time to live in seconds (default 10 minutes)

        Returns:
            Success status
        """
        if not self.client:
            return False

        try:
            key = f"query:{query}"
            self.client.setex(key, ttl, json.dumps(result))
            logger.debug(f"Cached query result: {query}")
            return True
        except Exception as e:
            logger.error(f"Error caching query: {e}")
            return False

    def get_cached_query(self, query: str) -> Optional[Any]:
        """Get cached query result."""
        if not self.client:
            return None

        try:
            key = f"query:{query}"
            data = self.client.get(key)
            if data:
                logger.debug(f"Cache hit: {query}")
                return json.loads(data)
            logger.debug(f"Cache miss: {query}")
        except Exception as e:
            logger.error(f"Error getting cached query: {e}")
        return None

    def invalidate_query_cache(self, pattern: str = "*") -> int:
        """
        Invalidate cached queries.

        Args:
            pattern: Pattern to match (e.g., "inventory_*")

        Returns:
            Number of keys deleted
        """
        if not self.client:
            return 0

        try:
            keys = self.client.keys(f"query:{pattern}")
            if keys:
                deleted = self.client.delete(*keys)
                logger.info(f"Invalidated {deleted} cached queries")
                return deleted
        except Exception as e:
            logger.error(f"Error invalidating cache: {e}")
        return 0

    # ===== Inventory Snapshot =====

    def cache_inventory_snapshot(self, products: List[Dict[str, Any]],
                                ttl: int = 60) -> bool:
        """
        Cache full inventory snapshot.

        Args:
            products: List of product dictionaries
            ttl: Time to live in seconds (default 1 minute)

        Returns:
            Success status
        """
        return self.cache_query_result("inventory_snapshot", products, ttl)

    def get_inventory_snapshot(self) -> Optional[List[Dict[str, Any]]]:
        """Get cached inventory snapshot."""
        return self.get_cached_query("inventory_snapshot")

    # ===== Statistics & Monitoring =====

    def increment_counter(self, counter_name: str, amount: int = 1) -> int:
        """
        Increment a counter (for analytics).

        Args:
            counter_name: Counter identifier
            amount: Amount to increment

        Returns:
            New counter value
        """
        if not self.client:
            return 0

        try:
            key = f"counter:{counter_name}"
            return self.client.incrby(key, amount)
        except Exception as e:
            logger.error(f"Error incrementing counter: {e}")
            return 0

    def get_counter(self, counter_name: str) -> int:
        """Get counter value."""
        if not self.client:
            return 0

        try:
            key = f"counter:{counter_name}"
            value = self.client.get(key)
            return int(value) if value else 0
        except Exception as e:
            logger.error(f"Error getting counter: {e}")
            return 0

    def set_flag(self, flag_name: str, value: bool, ttl: Optional[int] = None) -> bool:
        """
        Set a boolean flag.

        Args:
            flag_name: Flag identifier
            value: Boolean value
            ttl: Optional expiry time

        Returns:
            Success status
        """
        if not self.client:
            return False

        try:
            key = f"flag:{flag_name}"
            if ttl:
                self.client.setex(key, ttl, str(value))
            else:
                self.client.set(key, str(value))
            return True
        except Exception as e:
            logger.error(f"Error setting flag: {e}")
            return False

    def get_flag(self, flag_name: str, default: bool = False) -> bool:
        """Get flag value."""
        if not self.client:
            return default

        try:
            key = f"flag:{flag_name}"
            value = self.client.get(key)
            return value.decode() == "True" if value else default
        except Exception as e:
            logger.error(f"Error getting flag: {e}")
            return default

    # ===== Utilities =====

    def clear_all(self) -> bool:
        """Clear all cached data (use with caution)."""
        if not self.client:
            return False

        try:
            self.client.flushdb()
            logger.warning("Cleared all Redis data")
            return True
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if not self.client:
            return {"available": False}

        try:
            info = self.client.info()
            return {
                "available": True,
                "connected_clients": info.get("connected_clients", 0),
                "used_memory_human": info.get("used_memory_human", "N/A"),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "hit_rate": self._calculate_hit_rate(info)
            }
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {"available": False, "error": str(e)}

    def _calculate_hit_rate(self, info: Dict[str, Any]) -> float:
        """Calculate cache hit rate."""
        hits = info.get("keyspace_hits", 0)
        misses = info.get("keyspace_misses", 0)
        total = hits + misses
        return (hits / total * 100) if total > 0 else 0.0

# Singleton instance
_redis_cache_instance = None

def get_redis_cache() -> RedisCache:
    """Get singleton Redis cache instance."""
    global _redis_cache_instance
    if _redis_cache_instance is None:
        _redis_cache_instance = RedisCache()
    return _redis_cache_instance

# Test Redis functionality
if __name__ == "__main__":
    cache = RedisCache()

    if cache.is_available():
        print("✅ Redis connected successfully")

        # Test session management
        cache.create_session("test_session", {"user": "john", "role": "cashier"})
        session = cache.get_session("test_session")
        print(f"Session data: {session}")

        # Test voice history
        cache.add_voice_command("test_session", {
            "text": "sell 2 lattes",
            "intent": "sale",
            "success": True
        })
        history = cache.get_voice_history("test_session")
        print(f"Voice history: {history}")

        # Test caching
        cache.cache_query_result("test_query", {"result": "data"})
        result = cache.get_cached_query("test_query")
        print(f"Cached result: {result}")

        # Test counters
        cache.increment_counter("voice_commands")
        count = cache.get_counter("voice_commands")
        print(f"Voice commands count: {count}")

        # Get stats
        stats = cache.get_stats()
        print(f"Cache stats: {stats}")

    else:
        print("❌ Redis not available")