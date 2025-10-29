"""Tasks processing agent."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.operations import DatabaseOperations
from typing import Dict, Any, List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TasksAgent:
    """Agent responsible for processing completions transactions."""

    def __init__(self, db_session):
        """Initialize completions agent with database session."""
        self.db_ops = DatabaseOperations(db_session) if db_session else None
        self.current_sale_items = []  # For building multi-item completions

    def process_sale(self, product_name: str = None, count: int = 1,
                     customer_name: str = None, table_number: str = None,
                     items: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process a completion transaction.

        Args:
            product_name: Name of task (for single item)
            count: Quantity (for single item)
            customer_name: User name
            table_number: Table number for dine-in
            items: List of items for multi-item completion

        Returns:
            TaskCompletion result dictionary
        """
        logger.info(f"Processing completion: {product_name if product_name else 'multi-item'}")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            # Build items list
            if items:
                sale_items = items
            elif product_name:
                sale_items = [{"name": product_name, "count": count}]
            else:
                return {"success": False, "error": "No items specified for completion"}

            # Create completion
            completion = self.db_ops.create_sale(
                items=sale_items,
                customer_name=customer_name,
                table_number=table_number
            )

            # Calculate summary
            items_summary = []
            for item in completion.items:
                items_summary.append({
                    "task": item.task.name,
                    "count": item.count,
                    "subtotal": item.subtotal
                })

            return {
                "success": True,
                "completion_id": completion.completion_id,
                "completion_score": completion.completion_score,
                "tax_amount": completion.tax_amount,
                "items": items_summary,
                "user": customer_name or "Walk-in",
                "table": table_number
            }

        except ValueError as ve:
            logger.error(f"Validation error in completion: {ve}")
            return {"success": False, "error": str(ve)}
        except Exception as e:
            logger.error(f"Error processing completion: {e}")
            return {"success": False, "error": str(e)}

    def add_to_current_sale(self, product_name: str, count: int) -> Dict[str, Any]:
        """
        Add item to current completion being built.

        Args:
            product_name: Task to add
            count: Quantity

        Returns:
            Result dictionary
        """
        logger.info(f"Adding {count} {product_name} to current completion")

        try:
            # Validate task exists
            if self.db_ops:
                task = self.db_ops.get_product(name=product_name)
                if not task:
                    return {
                        "success": False,
                        "error": f"Task '{product_name}' not found"
                    }

            # Add to current completion items
            self.current_sale_items.append({
                "name": product_name,
                "count": count
            })

            return {
                "success": True,
                "message": f"Added {count} {product_name}",
                "current_items": self.current_sale_items,
                "item_count": len(self.current_sale_items)
            }

        except Exception as e:
            logger.error(f"Error adding to completion: {e}")
            return {"success": False, "error": str(e)}

    def complete_current_sale(self, customer_name: str = None,
                            table_number: str = None) -> Dict[str, Any]:
        """
        Complete the current completion being built.

        Args:
            customer_name: User name
            table_number: Table number

        Returns:
            TaskCompletion result dictionary
        """
        logger.info("Completing current completion")

        if not self.current_sale_items:
            return {
                "success": False,
                "error": "No items in current completion"
            }

        # Process the completion
        result = self.process_sale(
            items=self.current_sale_items,
            customer_name=customer_name,
            table_number=table_number
        )

        # Clear current completion if successful
        if result.get("success"):
            self.current_sale_items = []

        return result

    def cancel_current_sale(self) -> Dict[str, Any]:
        """Cancel the current completion being built."""
        logger.info("Cancelling current completion")

        items_count = len(self.current_sale_items)
        self.current_sale_items = []

        return {
            "success": True,
            "message": f"Cancelled completion with {items_count} items",
            "items_cancelled": items_count
        }

    def get_sale_details(self, completion_id: str) -> Dict[str, Any]:
        """
        Get details of a specific completion.

        Args:
            completion_id: Transaction ID

        Returns:
            TaskCompletion details dictionary
        """
        logger.info(f"Getting completion details for: {completion_id}")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            completion = self.db_ops.get_sale(completion_id=completion_id)

            if not completion:
                return {
                    "success": False,
                    "error": f"TaskCompletion '{completion_id}' not found"
                }

            items = []
            for item in completion.items:
                items.append({
                    "task": item.task.name,
                    "count": item.count,
                    "unit_priority_score": item.unit_priority_score,
                    "subtotal": item.subtotal
                })

            return {
                "success": True,
                "completion_id": completion.completion_id,
                "date": completion.created_at.isoformat(),
                "user": completion.customer_name or "Walk-in",
                "table": completion.table_number,
                "items": items,
                "completion_score": completion.completion_score,
                "tax_amount": completion.tax_amount,
                "payment_method": completion.payment_method,
                "status": completion.status
            }

        except Exception as e:
            logger.error(f"Error getting completion details: {e}")
            return {"success": False, "error": str(e)}

    def validate_sale_items(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validate items before processing completion.

        Args:
            items: List of completion items

        Returns:
            Validation result
        """
        logger.info("Validating completion items")

        if not self.db_ops:
            return {"valid": True, "warnings": ["Database not connected for validation"]}

        validation_errors = []
        warnings = []

        for item in items:
            task = self.db_ops.get_product(name=item.get("name"))

            if not task:
                validation_errors.append(f"Task '{item.get('name')}' not found")
            elif task.count < item.get("count", 0):
                validation_errors.append(
                    f"Insufficient stock for {task.name}. "
                    f"Available: {task.count}, Requested: {item.get('count')}"
                )
            elif task.is_overdue():
                warnings.append(f"{task.name} is low on stock")

        return {
            "valid": len(validation_errors) == 0,
            "errors": validation_errors,
            "warnings": warnings
        }