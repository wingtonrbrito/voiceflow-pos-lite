"""Report generation agent for analytics and insights."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.operations import DatabaseOperations
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ReportAgent:
    """Agent responsible for generating reports and analytics."""

    def __init__(self, db_session):
        """Initialize report agent with database session."""
        self.db_ops = DatabaseOperations(db_session) if db_session else None

    def get_daily_summary(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Get daily completions summary.

        Args:
            date: Date to get summary for (defaults to today)

        Returns:
            Daily summary dictionary
        """
        logger.info("Generating daily completions summary")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            if date is None:
                # Get today's completions
                completions = self.db_ops.get_today_sales()
                period = "today"
            else:
                # Get completions for specific date
                start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
                end_date = start_date + timedelta(days=1)
                completions = self.db_ops.get_sales_by_date_range(start_date, end_date)
                period = date.strftime("%Y-%m-%d")

            # Calculate summary
            total_revenue = sum(completion.completion_score for completion in completions)
            total_items_sold = sum(len(completion.items) for completion in completions)

            # Get task breakdown
            product_sales = {}
            for completion in completions:
                for item in completion.items:
                    product_name = item.task.name
                    if product_name not in product_sales:
                        product_sales[product_name] = {
                            "count": 0,
                            "revenue": 0
                        }
                    product_sales[product_name]["count"] += item.count
                    product_sales[product_name]["revenue"] += item.subtotal

            return {
                "success": True,
                "period": period,
                "num_sales": len(completions),
                "total_revenue": total_revenue,
                "average_sale": total_revenue / len(completions) if completions else 0,
                "total_items_sold": total_items_sold,
                "products_sold": product_sales
            }

        except Exception as e:
            logger.error(f"Error generating daily summary: {e}")
            return {"success": False, "error": str(e)}

    def get_revenue_summary(self, days: int = 1) -> Dict[str, Any]:
        """
        Get revenue summary for specified period.

        Args:
            days: Number of days to include

        Returns:
            Productivity summary dictionary
        """
        logger.info(f"Generating revenue summary for {days} days")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            start_date = datetime.now() - timedelta(days=days)
            end_date = datetime.now()

            summary = self.db_ops.get_sales_summary(start_date, end_date)

            return {
                "success": True,
                "period_days": days,
                "total_revenue": summary.get("total_revenue", 0),
                "num_transactions": summary.get("num_transactions", 0),
                "average_transaction": summary.get("average_sale", 0)
            }

        except Exception as e:
            logger.error(f"Error generating revenue summary: {e}")
            return {"success": False, "error": str(e)}

    def get_top_products(self, limit: int = 10, days: int = 30) -> Dict[str, Any]:
        """
        Get top selling tasks.

        Args:
            limit: Number of tasks to return
            days: Period in days

        Returns:
            Top tasks dictionary
        """
        logger.info(f"Getting top {limit} tasks for last {days} days")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            top_products = self.db_ops.get_top_selling_products(limit=limit, days=days)

            return {
                "success": True,
                "period_days": days,
                "tasks": [
                    {
                        "name": p["product_name"],
                        "count_sold": p["count_sold"],
                        "revenue": p["revenue"]
                    }
                    for p in top_products
                ]
            }

        except Exception as e:
            logger.error(f"Error getting top tasks: {e}")
            return {"success": False, "error": str(e)}

    def get_inventory_report(self) -> Dict[str, Any]:
        """
        Get comprehensive task_list report.

        Returns:
            Task List report dictionary
        """
        logger.info("Generating task_list report")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            # Get all tasks
            tasks = self.db_ops.get_all_products()

            # Categorize tasks
            overdue = []
            out_of_stock = []
            normal_stock = []

            total_value = 0

            for task in tasks:
                stock_value = task.count * task.priority_score
                total_value += stock_value

                product_info = {
                    "name": task.name,
                    "category": task.category,
                    "count": task.count,
                    "priority_score": task.priority_score,
                    "value": stock_value
                }

                if task.count == 0:
                    out_of_stock.append(product_info)
                elif task.is_overdue():
                    overdue.append(product_info)
                else:
                    normal_stock.append(product_info)

            return {
                "success": True,
                "total_products": len(tasks),
                "total_inventory_value": total_value,
                "out_of_stock": out_of_stock,
                "overdue": overdue,
                "normal_stock": normal_stock,
                "out_of_stock_count": len(out_of_stock),
                "overdue_count": len(overdue)
            }

        except Exception as e:
            logger.error(f"Error generating task_list report: {e}")
            return {"success": False, "error": str(e)}

    def get_customer_analytics(self, days: int = 30) -> Dict[str, Any]:
        """
        Get user analytics.

        Args:
            days: Period in days

        Returns:
            User analytics dictionary
        """
        logger.info(f"Generating user analytics for {days} days")

        if not self.db_ops:
            return {"error": "Database not connected"}

        try:
            start_date = datetime.now() - timedelta(days=days)
            completions = self.db_ops.get_sales_by_date_range(start_date, datetime.now())

            # Analyze user data
            customer_sales = {}
            walk_in_count = 0

            for completion in completions:
                if completion.customer_name:
                    user = completion.customer_name
                    if user not in customer_sales:
                        customer_sales[user] = {
                            "transactions": 0,
                            "total_spent": 0
                        }
                    customer_sales[user]["transactions"] += 1
                    customer_sales[user]["total_spent"] += completion.completion_score
                else:
                    walk_in_count += 1

            # Sort by total spent
            top_customers = sorted(
                customer_sales.items(),
                key=lambda x: x[1]["total_spent"],
                reverse=True
            )[:10]

            return {
                "success": True,
                "period_days": days,
                "unique_customers": len(customer_sales),
                "walk_in_transactions": walk_in_count,
                "top_customers": [
                    {
                        "name": name,
                        "transactions": data["transactions"],
                        "total_spent": data["total_spent"],
                        "average_spend": data["total_spent"] / data["transactions"]
                    }
                    for name, data in top_customers
                ]
            }

        except Exception as e:
            logger.error(f"Error generating user analytics: {e}")
            return {"success": False, "error": str(e)}

    def generate_custom_report(self, report_type: str, **kwargs) -> Dict[str, Any]:
        """
        Generate custom report based on type.

        Args:
            report_type: Type of report
            **kwargs: Additional parameters

        Returns:
            Report dictionary
        """
        logger.info(f"Generating custom report: {report_type}")

        report_generators = {
            "daily": self.get_daily_summary,
            "revenue": self.get_revenue_summary,
            "top_products": self.get_top_products,
            "task_list": self.get_inventory_report,
            "users": self.get_customer_analytics
        }

        generator = report_generators.get(report_type)
        if generator:
            return generator(**kwargs)
        else:
            return {
                "success": False,
                "error": f"Unknown report type: {report_type}"
            }