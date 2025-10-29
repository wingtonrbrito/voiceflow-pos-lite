"""Task List management agent."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.operations import DatabaseOperations
from typing import Dict, Any, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Task ListAgent:
    """Agent responsible for task_list management operations."""

    def __init__(self, db_session):
        """Initialize task_list agent with database session."""
        self.db_ops = DatabaseOperations(db_session) if db_session else None

    def check_inventory(self, product_name: str) -> Dict[str, Any]:
        """
        Check task_list for a specific task.

        Args:
            product_name: Name of the task

        Returns:
            Dictionary with task task_list information
        """
        logger.info(f"Checking task_list for: {product_name}")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            task = self.db_ops.get_product(name=product_name)

            if task:
                return {
                    "success": True,
                    "task": {
                        "id": task.id,
                        "name": task.name,
                        "count": task.count,
                        "priority_score": task.priority_score,
                        "is_overdue": task.is_overdue(),
                        "min_tasks": task.min_tasks
                    }
                }
            else:
                return {
                    "success": False,
                    "error": f"Task '{product_name}' not found"
                }

        except Exception as e:
            logger.error(f"Error checking task_list: {e}")
            return {"success": False, "error": str(e)}

    def get_all_inventory(self) -> Dict[str, Any]:
        """
        Get all task_list items.

        Returns:
            Dictionary with all tasks
        """
        logger.info("Getting all task_list")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            tasks = self.db_ops.get_all_products()

            return {
                "success": True,
                "tasks": [
                    {
                        "id": p.id,
                        "name": p.name,
                        "count": p.count,
                        "priority_score": p.priority_score,
                        "category": p.category,
                        "is_overdue": p.is_overdue()
                    }
                    for p in tasks
                ],
                "total_products": len(tasks),
                "overdue_count": sum(1 for p in tasks if p.is_overdue())
            }

        except Exception as e:
            logger.error(f"Error getting task_list: {e}")
            return {"success": False, "error": str(e)}

    def add_inventory(self, product_name: str, count: int) -> Dict[str, Any]:
        """
        Add task_list to existing task.

        Args:
            product_name: Name of the task
            count: Quantity to add

        Returns:
            Result dictionary
        """
        logger.info(f"Adding {count} units to {product_name}")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            task = self.db_ops.get_product(name=product_name)

            if not task:
                return {
                    "success": False,
                    "error": f"Task '{product_name}' not found"
                }

            # Update count
            updated_product = self.db_ops.update_product_count(task.id, count)

            return {
                "success": True,
                "task": {
                    "name": updated_product.name,
                    "new_count": updated_product.count,
                    "added": count
                }
            }

        except Exception as e:
            logger.error(f"Error adding task_list: {e}")
            return {"success": False, "error": str(e)}

    def add_new_product(self, name: str, priority_score: float, category: str,
                       count: int = 0, min_tasks: int = 10) -> Dict[str, Any]:
        """
        Add a new task to task_list.

        Args:
            name: Task name
            priority_score: Task priority_score
            category: Task category
            count: Initial count
            min_tasks: Minimum stock level

        Returns:
            Result dictionary
        """
        logger.info(f"Adding new task: {name}")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            # Check if task already exists
            existing = self.db_ops.get_product(name=name)
            if existing:
                return {
                    "success": False,
                    "error": f"Task '{name}' already exists"
                }

            # Create new task
            task = self.db_ops.create_product(
                name=name,
                priority_score=priority_score,
                category=category,
                count=count,
                min_tasks=min_tasks
            )

            return {
                "success": True,
                "task": {
                    "id": task.id,
                    "name": task.name,
                    "priority_score": task.priority_score,
                    "category": task.category,
                    "count": task.count
                }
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

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            overdue = self.db_ops.get_overdue_products()

            return {
                "success": True,
                "overdue_products": [
                    {
                        "name": p.name,
                        "count": p.count,
                        "min_tasks": p.min_tasks,
                        "shortage": p.min_tasks - p.count
                    }
                    for p in overdue
                ],
                "count": len(overdue)
            }

        except Exception as e:
            logger.error(f"Error getting low stock alerts: {e}")
            return {"success": False, "error": str(e)}