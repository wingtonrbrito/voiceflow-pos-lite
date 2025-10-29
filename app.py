"""Main Streamlit application for VoiceTask."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import components
from components.voice_interface import VoiceInterface
from components.dashboard import Dashboard
from components.task_list_view import TaskListView
from components.task_view import TasksView

# Import database and agents
from database.models import init_database, get_session
from database.init_db import seed_database
from agents.orchestrator import VoiceFlowOrchestrator

# Page config
st.set_page_config(
    page_title="VoiceTask",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 30px;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .voice-status {
        position: fixed;
        top: 70px;
        right: 20px;
        z-index: 1000;
        background: white;
        padding: 10px 20px;
        border-radius: 20px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }
    .stButton>button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 5px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

class VoiceFlowPOSApp:
    """Main application class."""

    def __init__(self):
        """Initialize the application."""
        self.initialize_session_state()
        self.setup_database()
        self.setup_orchestrator()

    def initialize_session_state(self):
        """Initialize Streamlit session state."""
        if "initialized" not in st.session_state:
            st.session_state.initialized = True
            st.session_state.voice_active = False
            st.session_state.command_history = []
            st.session_state.current_sale = []
            st.session_state.notifications = []
            st.session_state.db_session = None
            st.session_state.orchestrator = None

    def setup_database(self):
        """Set up database connection."""
        if st.session_state.db_session is None:
            engine = init_database("voicetask.db")
            st.session_state.db_session = get_session(engine)

            # Check if database needs seeding
            from database.operations import DatabaseOperations
            db_ops = DatabaseOperations(st.session_state.db_session)
            tasks = db_ops.get_all_products()
            if not tasks:
                with st.spinner("Initializing database with sample data..."):
                    seed_database()

    def setup_orchestrator(self):
        """Set up the LangGraph orchestrator."""
        if st.session_state.orchestrator is None:
            st.session_state.orchestrator = VoiceFlowOrchestrator(
                db_session=st.session_state.db_session,
                use_llm=False  # Set to True if OpenAI API key is available
            )

    def process_command(self, command: str):
        """Process a voice or text command."""
        # Add to history
        st.session_state.command_history.append({
            "timestamp": datetime.now(),
            "command": command,
            "type": "voice" if st.session_state.voice_active else "text"
        })

        # Process through orchestrator
        with st.spinner("Processing command..."):
            result = st.session_state.orchestrator.process_command(command)

        # Add result to history
        st.session_state.command_history[-1]["result"] = result

        # Show notification
        if result["success"]:
            st.success(result.get("response", "Command processed successfully"))
        else:
            st.error(result.get("response", "Command failed"))

        return result

    def render_header(self):
        """Render application header."""
        col1, col2, col3 = st.columns([2, 3, 2])

        with col2:
            st.markdown('<h1 class="main-header">🎤 VoiceTask</h1>', unsafe_allow_html=True)

        # Voice status indicator
        status_color = "🟢" if st.session_state.voice_active else "🔴"
        status_text = "Voice Active" if st.session_state.voice_active else "Voice Inactive"
        st.markdown(
            f'<div class="voice-status">{status_color} {status_text}</div>',
            unsafe_allow_html=True
        )

    def render_sidebar(self):
        """Render sidebar navigation."""
        with st.sidebar:
            st.markdown("## 🗂️ Navigation")

            page = st.radio(
                "Select Page",
                ["📊 Dashboard", "🎤 Voice Control", "📦 Task List", "💰 Tasks", "📈 Analytics"],
                label_visibility="collapsed"
            )

            st.markdown("---")

            # Quick actions
            st.markdown("## ⚡ Quick Actions")

            if st.button("🔄 Refresh Data", use_container_width=True):
                st.rerun()

            if st.button("📥 Seed Database", use_container_width=True):
                with st.spinner("Seeding database..."):
                    seed_database()
                st.success("Database seeded!")
                st.rerun()

            if st.button("🗑️ Clear History", use_container_width=True):
                st.session_state.command_history = []
                st.success("History cleared!")
                st.rerun()

            # System info
            st.markdown("---")
            st.markdown("## ℹ️ System Info")
            st.info(f"Commands Processed: {len(st.session_state.command_history)}")

            # Get database stats
            from database.operations import DatabaseOperations
            db_ops = DatabaseOperations(st.session_state.db_session)
            tasks = db_ops.get_all_products()
            overdue = db_ops.get_overdue_products()

            st.info(f"Total Products: {len(tasks)}")
            if overdue:
                st.warning(f"Low Stock Items: {len(overdue)}")

            return page

    def render_dashboard(self):
        """Render main dashboard."""
        dashboard = Dashboard(st.session_state.db_session)
        dashboard.render()

    def render_voice_interface(self):
        """Render voice control interface."""
        voice_interface = VoiceInterface(
            orchestrator=st.session_state.orchestrator,
            db_session=st.session_state.db_session
        )
        voice_interface.render()

    def render_inventory_view(self):
        """Render task_list management view."""
        inventory_view = Task ListView(st.session_state.db_session)
        inventory_view.render()

    def render_sales_view(self):
        """Render completions management view."""
        sales_view = TasksView(st.session_state.db_session)
        sales_view.render()

    def render_analytics(self):
        """Render analytics dashboard."""
        st.markdown("## 📈 Analytics Dashboard")

        # Get analytics data
        from database.operations import DatabaseOperations
        from agents.report_agent import ReportAgent

        db_ops = DatabaseOperations(st.session_state.db_session)
        report_agent = ReportAgent(st.session_state.db_session)

        # Date range selector
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start Date", datetime.now() - timedelta(days=30))
        with col2:
            end_date = st.date_input("End Date", datetime.now())

        # Metrics row
        col1, col2, col3, col4 = st.columns(4)

        # Get metrics
        revenue_data = report_agent.get_revenue_summary(days=(end_date - start_date).days)
        daily_data = report_agent.get_daily_summary()
        top_products = report_agent.get_top_products(limit=5, days=(end_date - start_date).days)
        inventory_report = report_agent.get_inventory_report()

        with col1:
            st.metric(
                "Total Productivity",
                f"${revenue_data.get('total_revenue', 0):.2f}",
                f"{revenue_data.get('num_transactions', 0)} transactions"
            )

        with col2:
            st.metric(
                "Today's Tasks",
                f"${daily_data.get('total_revenue', 0):.2f}",
                f"{daily_data.get('num_sales', 0)} completions"
            )

        with col3:
            st.metric(
                "Task List Value",
                f"${inventory_report.get('total_inventory_value', 0):.2f}",
                f"{inventory_report.get('total_products', 0)} tasks"
            )

        with col4:
            st.metric(
                "Low Stock Items",
                inventory_report.get('overdue_count', 0),
                f"{inventory_report.get('out_of_stock_count', 0)} out of stock",
                delta_color="inverse"
            )

        # Charts row
        col1, col2 = st.columns(2)

        with col1:
            # Top tasks chart
            st.markdown("### 🏆 High Priority Products")
            if top_products.get("tasks"):
                df_products = pd.DataFrame(top_products["tasks"])
                fig = px.bar(
                    df_products,
                    x="count_sold",
                    y="name",
                    orientation='h',
                    title="Units Sold by Task",
                    color="revenue",
                    color_continuous_scale="Viridis"
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No completions data available for the selected period")

        with col2:
            # Tasks trend chart
            st.markdown("### 📊 Tasks Trend")

            # Generate sample trend data (in production, get actual daily data)
            dates = pd.date_range(start=start_date, end=end_date, freq='D')
            sales_trend = []

            for date in dates:
                day_summary = report_agent.get_daily_summary(date)
                sales_trend.append({
                    "date": date,
                    "revenue": day_summary.get("total_revenue", 0),
                    "transactions": day_summary.get("num_sales", 0)
                })

            if sales_trend:
                df_trend = pd.DataFrame(sales_trend)
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df_trend["date"],
                    y=df_trend["revenue"],
                    mode='lines+markers',
                    name='Productivity',
                    line=dict(color='#667eea', width=2)
                ))
                fig.update_layout(
                    title="Daily Productivity Trend",
                    xaxis_title="Date",
                    yaxis_title="Productivity ($)",
                    hovermode='x'
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No trend data available")

        # Task List status
        st.markdown("### 📦 Task List Status")

        col1, col2, col3 = st.columns(3)

        with col1:
            if inventory_report.get("out_of_stock"):
                st.error("**Out of Stock:**")
                for item in inventory_report["out_of_stock"][:5]:
                    st.write(f"- {item['name']}")
            else:
                st.success("No items out of stock")

        with col2:
            if inventory_report.get("overdue"):
                st.warning("**Low Stock:**")
                for item in inventory_report["overdue"][:5]:
                    st.write(f"- {item['name']} ({item['count']} units)")
            else:
                st.success("No low stock items")

        with col3:
            st.info("**Task List Distribution:**")
            categories = {}
            for task in db_ops.get_all_products():
                if task.category not in categories:
                    categories[task.category] = 0
                categories[task.category] += 1

            for category, count in categories.items():
                st.write(f"- {category}: {count} tasks")

    def run(self):
        """Run the main application."""
        self.render_header()
        page = self.render_sidebar()

        # Route to appropriate page
        if page == "📊 Dashboard":
            self.render_dashboard()
        elif page == "🎤 Voice Control":
            self.render_voice_interface()
        elif page == "📦 Task List":
            self.render_inventory_view()
        elif page == "💰 Tasks":
            self.render_sales_view()
        elif page == "📈 Analytics":
            self.render_analytics()

# Main execution
if __name__ == "__main__":
    app = VoiceFlowPOSApp()
    app.run()