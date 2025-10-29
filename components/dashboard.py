"""Main dashboard component."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from database.operations import DatabaseOperations
from agents.report_agent import ReportAgent

class Dashboard:
    """Main dashboard display."""

    def __init__(self, db_session):
        """Initialize dashboard."""
        self.db_ops = DatabaseOperations(db_session)
        self.report_agent = ReportAgent(db_session)

    def render(self):
        """Render the dashboard."""
        st.markdown("## 📊 Real-time Dashboard")

        # Refresh button
        if st.button("🔄 Refresh", type="secondary"):
            st.rerun()

        # Key metrics
        self._render_key_metrics()

        # Charts
        col1, col2 = st.columns(2)

        with col1:
            self._render_sales_chart()
            self._render_inventory_alerts()

        with col2:
            self._render_top_products_chart()
            self._render_recent_transactions()

    def _render_key_metrics(self):
        """Render key performance metrics."""
        col1, col2, col3, col4 = st.columns(4)

        # Get today's data
        daily_summary = self.report_agent.get_daily_summary()
        inventory_report = self.report_agent.get_inventory_report()

        with col1:
            st.metric(
                "Today's Productivity",
                f"${daily_summary.get('total_revenue', 0):.2f}",
                f"{daily_summary.get('num_sales', 0)} completions"
            )

        with col2:
            avg_sale = daily_summary.get('average_sale', 0)
            st.metric(
                "Average TaskCompletion",
                f"${avg_sale:.2f}",
                "per transaction"
            )

        with col3:
            st.metric(
                "Total Products",
                inventory_report.get('total_products', 0),
                f"${inventory_report.get('total_inventory_value', 0):.0f} value"
            )

        with col4:
            overdue = inventory_report.get('overdue_count', 0)
            out_stock = inventory_report.get('out_of_stock_count', 0)
            st.metric(
                "Stock Alerts",
                overdue + out_stock,
                f"{overdue} low, {out_stock} out",
                delta_color="inverse"
            )

    def _render_sales_chart(self):
        """Render completions trend chart."""
        st.markdown("### 📈 Tasks Trend (Last 7 Days)")

        # Get last 7 days of data
        sales_data = []
        for i in range(7):
            date = datetime.now() - timedelta(days=i)
            summary = self.report_agent.get_daily_summary(date)
            sales_data.append({
                "Date": date.strftime("%m/%d"),
                "Productivity": summary.get("total_revenue", 0),
                "Tasks": summary.get("num_sales", 0)
            })

        df = pd.DataFrame(sales_data)
        df = df.sort_values("Date")

        # Create chart
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=df["Date"],
            y=df["Productivity"],
            name="Productivity",
            marker_color='#667eea',
            text=df["Productivity"].apply(lambda x: f"${x:.0f}"),
            textposition='auto'
        ))

        fig.update_layout(
            showlegend=False,
            height=300,
            margin=dict(l=0, r=0, t=0, b=0),
            xaxis_title="",
            yaxis_title="Productivity ($)"
        )

        st.plotly_chart(fig, use_container_width=True)

    def _render_top_products_chart(self):
        """Render top selling tasks chart."""
        st.markdown("### 🏆 High Priority Products")

        # Get top tasks
        top_products = self.report_agent.get_top_products(limit=5, days=7)

        if top_products.get("tasks"):
            df = pd.DataFrame(top_products["tasks"])

            fig = px.bar(
                df,
                x="count_sold",
                y="name",
                orientation='h',
                color="revenue",
                color_continuous_scale="Viridis",
                text="count_sold"
            )

            fig.update_layout(
                showlegend=False,
                height=300,
                margin=dict(l=0, r=0, t=0, b=0),
                xaxis_title="Units Sold",
                yaxis_title="",
                coloraxis_showscale=False
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No completions data available yet")

    def _render_inventory_alerts(self):
        """Render task_list alerts."""
        st.markdown("### ⚠️ Task List Alerts")

        # Get low stock tasks
        overdue = self.db_ops.get_overdue_products()

        if overdue:
            alert_data = []
            for task in overdue[:5]:  # Show top 5
                alert_data.append({
                    "Task": task.name,
                    "Current": task.count,
                    "Min Required": task.min_tasks,
                    "Status": "🔴 Out" if task.count == 0 else "🟡 Low"
                })

            df = pd.DataFrame(alert_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.success("✅ All task_list levels are healthy")

    def _render_recent_transactions(self):
        """Render recent transactions."""
        st.markdown("### 💳 Recent Transactions")

        # Get today's completions
        completions = self.db_ops.get_today_sales()

        if completions:
            transaction_data = []
            for completion in completions[-5:]:  # Last 5 transactions
                items_count = len(completion.items)
                items_text = f"{items_count} item{'s' if items_count > 1 else ''}"

                transaction_data.append({
                    "Time": completion.created_at.strftime("%H:%M"),
                    "ID": completion.completion_id[-6:],
                    "Items": items_text,
                    "Total": f"${completion.completion_score:.2f}",
                    "User": completion.customer_name or "Walk-in"
                })

            df = pd.DataFrame(transaction_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No transactions today yet")