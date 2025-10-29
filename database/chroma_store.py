"""ChromaDB integration for semantic product search and storage."""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
import logging
from langchain_community.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
import os
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ProductVectorStore:
    """
    ChromaDB-based product store with semantic search capabilities.
    OVERLAPPING SKILL: ChromaDB usage across all 4 projects.
    """

    def __init__(self, persist_directory: str = "./chroma_db", use_openai: bool = True):
        """
        Initialize ChromaDB vector store for products.

        Args:
            persist_directory: Directory to persist ChromaDB data
            use_openai: Whether to use OpenAI embeddings (requires API key)
        """
        self.persist_directory = persist_directory
        self.collection_name = "products"

        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # Initialize embeddings
        if use_openai and os.getenv("OPENAI_API_KEY"):
            self.embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
            logger.info("Using OpenAI embeddings for semantic search")
        else:
            # Fallback to ChromaDB's default embeddings
            self.embeddings = None
            logger.info("Using default ChromaDB embeddings")

        # Get or create collection
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"Loaded existing collection: {self.collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "POS product catalog with semantic search"}
            )
            logger.info(f"Created new collection: {self.collection_name}")

    def add_product(self, product_id: str, product_data: Dict[str, Any]) -> bool:
        """
        Add or update a product in the vector store.

        Args:
            product_id: Unique product identifier
            product_data: Product information (name, category, price, description, etc.)

        Returns:
            Success status
        """
        try:
            # Create searchable text from product data
            searchable_text = self._create_searchable_text(product_data)

            # Add to collection
            self.collection.upsert(
                ids=[product_id],
                documents=[searchable_text],
                metadatas=[{
                    "name": product_data.get("name", ""),
                    "category": product_data.get("category", ""),
                    "price": float(product_data.get("price", 0)),
                    "quantity": int(product_data.get("quantity", 0)),
                    "min_stock": int(product_data.get("min_stock", 10)),
                    "is_active": product_data.get("is_active", True),
                    "description": product_data.get("description", ""),
                    "barcode": product_data.get("barcode", "")
                }]
            )

            logger.info(f"Added/updated product: {product_id} - {product_data.get('name')}")
            return True

        except Exception as e:
            logger.error(f"Error adding product to ChromaDB: {e}")
            return False

    def add_products_bulk(self, products: List[Dict[str, Any]]) -> int:
        """
        Bulk add products to the vector store.

        Args:
            products: List of product dictionaries with 'id' field

        Returns:
            Number of successfully added products
        """
        success_count = 0
        ids = []
        documents = []
        metadatas = []

        for product in products:
            product_id = str(product.get("id", product.get("name", "unknown")))
            searchable_text = self._create_searchable_text(product)

            ids.append(product_id)
            documents.append(searchable_text)
            metadatas.append({
                "name": product.get("name", ""),
                "category": product.get("category", ""),
                "price": float(product.get("price", 0)),
                "quantity": int(product.get("quantity", 0)),
                "min_stock": int(product.get("min_stock", 10)),
                "is_active": product.get("is_active", True),
                "description": product.get("description", ""),
                "barcode": product.get("barcode", "")
            })

        try:
            self.collection.upsert(
                ids=ids,
                documents=documents,
                metadatas=metadatas
            )
            success_count = len(ids)
            logger.info(f"Bulk added {success_count} products to ChromaDB")
        except Exception as e:
            logger.error(f"Error bulk adding products: {e}")

        return success_count

    def semantic_search(self, query: str, n_results: int = 5,
                       category_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Perform semantic search for products.
        This enables fuzzy matching: "coffee" finds "latte", "espresso", etc.

        Args:
            query: Search query (e.g., "coffee drink", "sweet pastry")
            n_results: Number of results to return
            category_filter: Optional category to filter by

        Returns:
            List of matching products with relevance scores
        """
        try:
            # Build where clause for filtering
            where_clause = {}
            if category_filter:
                where_clause["category"] = category_filter

            # Perform search
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where_clause if where_clause else None
            )

            # Format results
            products = []
            if results and results["ids"]:
                for i, product_id in enumerate(results["ids"][0]):
                    metadata = results["metadatas"][0][i]
                    distance = results["distances"][0][i] if "distances" in results else None

                    products.append({
                        "id": product_id,
                        "name": metadata.get("name"),
                        "category": metadata.get("category"),
                        "price": metadata.get("price"),
                        "quantity": metadata.get("quantity"),
                        "min_stock": metadata.get("min_stock"),
                        "is_active": metadata.get("is_active"),
                        "description": metadata.get("description"),
                        "relevance_score": 1 - distance if distance else 1.0
                    })

            logger.info(f"Semantic search for '{query}' returned {len(products)} results")
            return products

        except Exception as e:
            logger.error(f"Error in semantic search: {e}")
            return []

    def get_product_by_id(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific product by ID."""
        try:
            result = self.collection.get(ids=[product_id])
            if result and result["ids"]:
                metadata = result["metadatas"][0]
                return {
                    "id": product_id,
                    "name": metadata.get("name"),
                    "category": metadata.get("category"),
                    "price": metadata.get("price"),
                    "quantity": metadata.get("quantity"),
                    "min_stock": metadata.get("min_stock"),
                    "is_active": metadata.get("is_active"),
                    "description": metadata.get("description")
                }
        except Exception as e:
            logger.error(f"Error getting product by ID: {e}")
        return None

    def get_all_products(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all products, optionally filtered by category."""
        try:
            where_clause = {"category": category} if category else None
            results = self.collection.get(where=where_clause)

            products = []
            if results and results["ids"]:
                for i, product_id in enumerate(results["ids"]):
                    metadata = results["metadatas"][i]
                    products.append({
                        "id": product_id,
                        "name": metadata.get("name"),
                        "category": metadata.get("category"),
                        "price": metadata.get("price"),
                        "quantity": metadata.get("quantity"),
                        "min_stock": metadata.get("min_stock"),
                        "is_active": metadata.get("is_active"),
                        "description": metadata.get("description")
                    })

            return products

        except Exception as e:
            logger.error(f"Error getting all products: {e}")
            return []

    def update_product_quantity(self, product_id: str, quantity_change: int) -> bool:
        """
        Update product quantity (for inventory management).

        Args:
            product_id: Product ID
            quantity_change: Amount to add/subtract

        Returns:
            Success status
        """
        try:
            # Get current product
            product = self.get_product_by_id(product_id)
            if not product:
                return False

            # Update quantity
            new_quantity = max(0, product["quantity"] + quantity_change)

            # Update in ChromaDB
            self.collection.update(
                ids=[product_id],
                metadatas=[{
                    "name": product["name"],
                    "category": product["category"],
                    "price": product["price"],
                    "quantity": new_quantity,
                    "min_stock": product["min_stock"],
                    "is_active": product["is_active"],
                    "description": product.get("description", ""),
                    "barcode": product.get("barcode", "")
                }]
            )

            logger.info(f"Updated quantity for {product_id}: {product['quantity']} → {new_quantity}")
            return True

        except Exception as e:
            logger.error(f"Error updating product quantity: {e}")
            return False

    def get_low_stock_products(self) -> List[Dict[str, Any]]:
        """Get products with quantity <= min_stock."""
        all_products = self.get_all_products()
        return [p for p in all_products if p["quantity"] <= p["min_stock"]]

    def delete_product(self, product_id: str) -> bool:
        """Delete a product from the store."""
        try:
            self.collection.delete(ids=[product_id])
            logger.info(f"Deleted product: {product_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting product: {e}")
            return False

    def _create_searchable_text(self, product_data: Dict[str, Any]) -> str:
        """
        Create rich searchable text for semantic embeddings.
        This enables natural language matching.
        """
        parts = [
            product_data.get("name", ""),
            product_data.get("category", ""),
            product_data.get("description", ""),
        ]

        # Add semantic context
        name = product_data.get("name", "").lower()
        if "coffee" in name or "latte" in name or "espresso" in name:
            parts.append("hot beverage coffee drink caffeine")
        if "cookie" in name or "muffin" in name or "croissant" in name:
            parts.append("pastry baked goods dessert sweet")
        if "smoothie" in name or "juice" in name:
            parts.append("cold drink refreshing healthy")

        return " ".join(filter(None, parts))

    def reset_collection(self):
        """Reset the collection (for testing/development)."""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(name=self.collection_name)
            logger.info("Collection reset successfully")
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")

# Convenience functions
def initialize_product_store(sample_data: bool = True) -> ProductVectorStore:
    """Initialize product store with optional sample data."""
    store = ProductVectorStore()

    if sample_data:
        # Add sample products
        sample_products = [
            {
                "id": "1",
                "name": "Espresso",
                "category": "Coffee",
                "price": 2.99,
                "quantity": 100,
                "min_stock": 20,
                "description": "Rich Italian espresso shot"
            },
            {
                "id": "2",
                "name": "Latte",
                "category": "Coffee",
                "price": 4.99,
                "quantity": 100,
                "min_stock": 20,
                "description": "Smooth espresso with steamed milk"
            },
            {
                "id": "3",
                "name": "Chocolate Chip Cookie",
                "category": "Pastries",
                "price": 2.49,
                "quantity": 40,
                "min_stock": 15,
                "description": "Freshly baked chocolate chip cookie"
            }
        ]

        store.add_products_bulk(sample_products)

    return store

# Test semantic search
if __name__ == "__main__":
    store = initialize_product_store(sample_data=True)

    # Test semantic search
    print("\n🔍 Semantic Search Test:")
    print("\nSearching for 'coffee drink':")
    results = store.semantic_search("coffee drink", n_results=3)
    for r in results:
        print(f"  - {r['name']} (relevance: {r['relevance_score']:.2f})")

    print("\nSearching for 'sweet treat':")
    results = store.semantic_search("sweet treat", n_results=3)
    for r in results:
        print(f"  - {r['name']} (relevance: {r['relevance_score']:.2f})")