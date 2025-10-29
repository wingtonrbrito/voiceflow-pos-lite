"""Task List management view component."""

import streamlit as st
import pandas as pd
from database.operations import DatabaseOperations

class Task ListView:
    """Task List management interface."""

    def __init__(self, db_session):
        """Initialize task_list view."""
        self.db_ops = DatabaseOperations(db_session)

    def render(self):
        """Render the task_list management view."""
        st.markdown("## 📦 Task List Management")

        # Tabs for different views
        tab1, tab2, tab3 = st.tabs(["📋 Current Task List", "➕ Add Task", "📊 Stock Adjustments"])

        with tab1:
            self._render_inventory_list()

        with tab2:
            self._render_add_product()

        with tab3:
            self._render_stock_adjustments()

    def _render_inventory_list(self):
        """Render current task_list list."""
        # Filter options
        col1, col2, col3 = st.columns(3)

        with col1:
            category_filter = st.selectbox(
                "Filter by Category",
                ["All"] + self._get_categories()
            )

        with col2:
            stock_filter = st.selectbox(
                "Stock Status",
                ["All", "In Stock", "Low Stock", "Out of Stock"]
            )

        with col3:
            search = st.text_input("Search Task", placeholder="Enter task name...")

        # Get tasks
        tasks = self.db_ops.get_all_products()

        # Apply filters
        filtered_products = []
        for task in tasks:
            # Category filter
            if category_filter != "All" and task.category != category_filter:
                continue

            # Stock filter
            if stock_filter == "In Stock" and task.count <= task.min_tasks:
                continue
            elif stock_filter == "Low Stock" and (task.count == 0 or task.count > task.min_tasks):
                continue
            elif stock_filter == "Out of Stock" and task.count > 0:
                continue

            # Search filter
            if search and search.lower() not in task.name.lower():
                continue

            filtered_products.append(task)

        # Display tasks
        if filtered_products:
            inventory_data = []
            for task in filtered_products:
                # Determine status
                if task.count == 0:
                    status = "🔴 Out of Stock"
                elif task.count <= task.min_tasks:
                    status = "🟡 Low Stock"
                else:
                    status = "🟢 In Stock"

                inventory_data.append({
                    "ID": task.id,
                    "Task": task.name,
                    "Category": task.category,
                    "Price": f"${task.priority_score:.2f}",
                    "Quantity": task.count,
                    "Min Stock": task.min_tasks,
                    "Status": status,
                    "Value": f"${task.count * task.priority_score:.2f}"
                })

            df = pd.DataFrame(inventory_data)

            # Display with selection
            selected = st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                selection_mode="single-row",
                on_select="rerun"
            )

            # Actions for selected task
            if selected.selection.rows:
                selected_row = selected.selection.rows[0]
                selected_product = filtered_products[selected_row]

                st.markdown("### 🔧 Task Actions")
                col1, col2, col3 = st.columns(3)

                with col1:
                    new_priority_score = st.number_input(
                        "Update Price",
                        value=selected_product.priority_score,
                        min_value=0.01,
                        step=0.01
                    )
                    if st.button("Update Price", use_container_width=True):
                        selected_product.priority_score = new_priority_score
                        self.db_ops.session.commit()
                        st.success(f"Price updated to ${new_priority_score:.2f}")
                        st.rerun()

                with col2:
                    min_tasks = st.number_input(
                        "Update Min Stock",
                        value=selected_product.min_tasks,
                        min_value=0
                    )
                    if st.button("Update Min Stock", use_container_width=True):
                        selected_product.min_tasks = min_tasks
                        self.db_ops.session.commit()
                        st.success(f"Min stock updated to {min_tasks}")
                        st.rerun()

                with col3:
                    if st.button(
                        "Deactivate" if selected_product.is_active else "Activate",
                        use_container_width=True,
                        type="secondary"
                    ):
                        selected_product.is_active = not selected_product.is_active
                        self.db_ops.session.commit()
                        status = "activated" if selected_product.is_active else "deactivated"
                        st.success(f"Task {status}")
                        st.rerun()

        else:
            st.info("No tasks found matching the filters")

    def _render_add_product(self):
        """Render add new task form."""
        st.markdown("### Add New Task")

        with st.form("add_product_form"):
            col1, col2 = st.columns(2)

            with col1:
                name = st.text_input("Task Name", placeholder="e.g., Iced Latte")
                category = st.selectbox(
                    "Category",
                    ["Coffee", "Cold Drinks", "Pastries", "Food", "Retail"]
                )
                priority_score = st.number_input("Price ($)", min_value=0.01, value=5.00, step=0.01)

            with col2:
                initial_count = st.number_input("Initial Quantity", min_value=0, value=50)
                min_tasks = st.number_input("Minimum Stock Level", min_value=0, value=10)
                barcode = st.text_input("Barcode (Optional)", placeholder="123456789")

            description = st.text_area("Description (Optional)", placeholder="Task description...")

            submitted = st.form_submit_button("Add Task", type="primary", use_container_width=True)

            if submitted:
                if name:
                    try:
                        task = self.db_ops.create_product(
                            name=name,
                            category=category,
                            priority_score=priority_score,
                            count=initial_count,
                            min_tasks=min_tasks,
                            barcode=barcode if barcode else None,
                            description=description if description else None
                        )
                        st.success(f"✅ Task '{name}' added successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error adding task: {e}")
                else:
                    st.error("Please enter a task name")

    def _render_stock_adjustments(self):
        """Render stock adjustment interface."""
        st.markdown("### Stock Adjustments")

        # Task selector
        tasks = self.db_ops.get_all_products()
        product_names = [p.name for p in tasks]

        selected_product_name = st.selectbox(
            "Select Task",
            product_names if product_names else ["No tasks available"]
        )

        if selected_product_name and selected_product_name != "No tasks available":
            task = self.db_ops.get_product(name=selected_product_name)

            if task:
                # Show current stock
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Current Stock", task.count)
                with col2:
                    st.metric("Min Stock", task.min_tasks)
                with col3:
                    status = "🟢 Healthy" if task.count > task.min_tasks else "🟡 Low"
                    st.metric("Status", status)

                # Adjustment form
                st.markdown("#### Make Adjustment")
                col1, col2 = st.columns(2)

                with col1:
                    adjustment_type = st.radio(
                        "Adjustment Type",
                        ["Add Stock", "Remove Stock", "Set Stock Level"]
                    )

                with col2:
                    if adjustment_type == "Set Stock Level":
                        count = st.number_input(
                            "New Stock Level",
                            min_value=0,
                            value=task.count
                        )
                    else:
                        count = st.number_input(
                            f"Quantity to {adjustment_type.split()[0]}",
                            min_value=1,
                            value=10
                        )

                reason = st.text_area(
                    "Reason for Adjustment",
                    placeholder="e.g., Received shipment, Task List count correction, Damaged goods..."
                )

                if st.button("Apply Adjustment", type="primary", use_container_width=True):
                    if reason:
                        try:
                            if adjustment_type == "Add Stock":
                                self.db_ops.update_product_count(task.id, count)
                                st.success(f"✅ Added {count} units to {task.name}")
                            elif adjustment_type == "Remove Stock":
                                self.db_ops.update_product_count(task.id, -count)
                                st.success(f"✅ Removed {count} units from {task.name}")
                            else:  # Set Stock Level
                                difference = count - task.count
                                self.db_ops.update_product_count(task.id, difference)
                                st.success(f"✅ Set {task.name} stock to {count} units")

                            st.rerun()
                        except Exception as e:
                            st.error(f"Error adjusting stock: {e}")
                    else:
                        st.error("Please provide a reason for the adjustment")

    def _get_categories(self):
        """Get list of unique categories."""
        tasks = self.db_ops.get_all_products()
        categories = list(set(p.category for p in tasks))
        return sorted(categories)