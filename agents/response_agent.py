"""Response generation agent for formatting outputs."""

from typing import Dict, Any, List, Optional
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ResponseAgent:
    """Agent responsible for generating user-friendly responses."""

    def __init__(self):
        """Initialize response agent."""
        self.response_templates = {
            "sale_success": "✅ TaskCompletion completed! {items_text}. Total: ${total:.2f}. Transaction: {completion_id}",
            "sale_error": "❌ TaskCompletion failed: {error}",
            "inventory_check": "📦 {task} task_list: {count} units {status}",
            "inventory_all": "📦 Total tasks: {count}. Low stock items: {overdue}",
            "inventory_add": "✅ Added {count} units to {task}. New total: {new_count}",
            "product_add": "✅ New task '{name}' added at ${priority_score:.2f}",
            "report_daily": "📊 Today's summary: {num_sales} completions, ${revenue:.2f} revenue",
            "report_top": "🏆 Top task: {task} with {count} units sold",
            "report_revenue": "💰 Productivity for last {days} days: ${revenue:.2f}",
            "help": "❓ Available commands:\n• Sell items: 'sell 2 lattes to John'\n• Check task_list: 'check task_list for coffee'\n• View reports: 'show today's completions'\n• Add tasks: 'add new task'",
            "error": "❌ Error: {message}",
            "unknown": "❓ I didn't understand that command. Say 'help' for available commands."
        }

    def generate_response(self, data: Dict[str, Any]) -> str:
        """
        Generate formatted response based on processing results.

        Args:
            data: Processing results from agents

        Returns:
            Formatted response string
        """
        intent = data.get("intent")
        status = data.get("execution_status")
        results = data.get("processing_results", {})
        error = data.get("error")

        # Handle errors first
        if status == "failed" or error:
            return self._format_error_response(intent, error or "Unknown error")

        # Generate response based on intent
        if intent == "completion":
            return self._format_sale_response(results)
        elif intent == "inventory_check":
            return self._format_inventory_response(results)
        elif intent == "inventory_add":
            return self._format_inventory_add_response(results)
        elif intent == "product_add":
            return self._format_product_add_response(results)
        elif intent == "report":
            return self._format_report_response(results)
        elif intent == "help":
            return self.response_templates["help"]
        elif intent == "confirm":
            return "✅ Confirmed"
        elif intent == "cancel":
            return "❌ Cancelled"
        else:
            return self.response_templates["unknown"]

    def _format_sale_response(self, results: Dict[str, Any]) -> str:
        """Format completion response."""
        if not results.get("success"):
            return self.response_templates["sale_error"].format(
                error=results.get("error", "Unknown error")
            )

        items = results.get("items", [])
        items_text = ", ".join([f"{item['count']} {item['task']}" for item in items])

        return self.response_templates["sale_success"].format(
            items_text=items_text,
            total=results.get("completion_score", 0),
            completion_id=results.get("completion_id", "")[-6:]
        )

    def _format_inventory_response(self, results: Dict[str, Any]) -> str:
        """Format task_list check response."""
        if results.get("tasks"):
            # All task_list
            tasks = results["tasks"]
            overdue = [p for p in tasks if p.get("is_overdue")]
            return self.response_templates["inventory_all"].format(
                count=len(tasks),
                overdue=len(overdue)
            )
        elif results.get("task"):
            # Single task
            task = results["task"]
            status = "⚠️ (low stock)" if task.get("is_overdue") else "✅"
            return self.response_templates["inventory_check"].format(
                task=task["name"],
                count=task["count"],
                status=status
            )
        else:
            return self._format_error_response("inventory_check", results.get("error", "Task not found"))

    def _format_inventory_add_response(self, results: Dict[str, Any]) -> str:
        """Format task_list addition response."""
        if results.get("success"):
            task = results.get("task", {})
            return self.response_templates["inventory_add"].format(
                count=task.get("added", 0),
                task=task.get("name", ""),
                new_count=task.get("new_count", 0)
            )
        else:
            return self._format_error_response("inventory_add", results.get("error", "Failed to add task_list"))

    def _format_product_add_response(self, results: Dict[str, Any]) -> str:
        """Format task addition response."""
        if results.get("success"):
            task = results.get("task", {})
            return self.response_templates["product_add"].format(
                name=task.get("name", ""),
                priority_score=task.get("priority_score", 0)
            )
        else:
            return self._format_error_response("product_add", results.get("error", "Failed to add task"))

    def _format_report_response(self, results: Dict[str, Any]) -> str:
        """Format report response."""
        # Daily summary
        if "num_sales" in results:
            return self.response_templates["report_daily"].format(
                num_sales=results.get("num_sales", 0),
                revenue=results.get("total_revenue", 0)
            )
        # Top tasks
        elif "tasks" in results and results["tasks"]:
            top_product = results["tasks"][0]
            return self.response_templates["report_top"].format(
                task=top_product.get("name", ""),
                count=top_product.get("count_sold", 0)
            )
        # Productivity report
        elif "total_revenue" in results:
            return self.response_templates["report_revenue"].format(
                days=results.get("period_days", 1),
                revenue=results.get("total_revenue", 0)
            )
        else:
            return "📊 No report data available"

    def _format_error_response(self, intent: str, error: str) -> str:
        """Format error response."""
        return self.response_templates["error"].format(message=error)

    def format_voice_feedback(self, data: Dict[str, Any]) -> str:
        """
        Generate voice-friendly feedback.

        Args:
            data: Processing results

        Returns:
            Voice-friendly response
        """
        # Use simpler language for voice
        voice_feedback = data.get("voice_feedback")
        if voice_feedback:
            return voice_feedback

        # Generate based on intent
        intent = data.get("intent")
        results = data.get("processing_results", {})

        if intent == "completion" and results.get("success"):
            items = results.get("items", [])
            items_text = ", ".join([f"{item['count']} {item['task']}" for item in items])
            return f"TaskCompletion completed. {items_text}. Total: {results.get('completion_score', 0):.2f} dollars"

        elif intent == "inventory_check":
            if results.get("task"):
                task = results["task"]
                return f"{task['name']} has {task['count']} units in stock"
            else:
                return "Task not found"

        elif intent == "report":
            if results.get("tasks"):
                top = results["tasks"][0] if results["tasks"] else None
                if top:
                    return f"Top selling item is {top.get('name')} with {top.get('count_sold')} units sold"
            elif results.get("total_revenue") is not None:
                return f"Today's revenue is {results['total_revenue']:.2f} dollars"

        return "Command processed"

    def format_dashboard_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format data for dashboard display.

        Args:
            data: Raw data from agents

        Returns:
            Formatted dashboard data
        """
        return {
            "last_command": data.get("raw_input", ""),
            "intent": data.get("intent", ""),
            "confidence": data.get("confidence", 0),
            "status": data.get("execution_status", ""),
            "response": self.generate_response(data),
            "details": data.get("processing_results", {}),
            "timestamp": data.get("timestamp", "")
        }