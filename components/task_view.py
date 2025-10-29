"""Tasks management view component."""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from database.operations import DatabaseOperations

class TasksView:
    """Tasks management interface."""

    def __init__(self, db_session):
        """Initialize completions view."""
        self.db_ops = DatabaseOperations(db_session)

    def render(self):
        """Render the completions management view."""
        st.markdown("## 💰 Tasks Management")

        # Tabs for different views
        tab1, tab2, tab3, tab4 = st.tabs(["🛒 New TaskCompletion", "📜 Transaction History", "🧾 Receipt Viewer", "💳 Refunds"])

        with tab1:
            self._render_new_sale()

        with tab2:
            self._render_transaction_history()

        with tab3:
            self._render_receipt_viewer()

        with tab4:
            self._render_refunds()

    def _render_new_sale(self):
        """Render new completion interface."""
        st.markdown("### Create New TaskCompletion")

        # Initialize completion items in session state
        if "current_sale_items" not in st.session_state:
            st.session_state.current_sale_items = []

        # Task selection
        col1, col2, col3 = st.columns([3, 1, 1])

        tasks = self.db_ops.get_all_products(active_only=True)
        product_names = [p.name for p in tasks]

        with col1:
            selected_product = st.selectbox(
                "Select Task",
                product_names if product_names else ["No tasks available"]
            )

        with col2:
            count = st.number_input("Quantity", min_value=1, value=1)

        with col3:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Add to TaskCompletion", type="primary", use_container_width=True):
                if selected_product and selected_product != "No tasks available":
                    task = self.db_ops.get_product(name=selected_product)
                    if task:
                        if task.count >= count:
                            st.session_state.current_sale_items.append({
                                "name": task.name,
                                "count": count,
                                "priority_score": task.priority_score,
                                "subtotal": task.priority_score * count
                            })
                            st.success(f"Added {count} x {task.name}")
                            st.rerun()
                        else:
                            st.error(f"Insufficient stock! Only {task.count} available")

        # Display current completion items
        if st.session_state.current_sale_items:
            st.markdown("#### Current TaskCompletion Items")

            # Convert to dataframe
            df = pd.DataFrame(st.session_state.current_sale_items)
            df["Price"] = df["priority_score"].apply(lambda x: f"${x:.2f}")
            df["Subtotal"] = df["subtotal"].apply(lambda x: f"${x:.2f}")
            df = df[["name", "count", "Price", "Subtotal"]]
            df.columns = ["Task", "Qty", "Price", "Subtotal"]

            st.dataframe(df, use_container_width=True, hide_index=True)

            # Calculate totals
            subtotal = sum(item["subtotal"] for item in st.session_state.current_sale_items)
            tax = subtotal * 0.1  # 10% tax
            total = subtotal + tax

            # Display totals
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Subtotal", f"${subtotal:.2f}")
            with col2:
                st.metric("Tax (10%)", f"${tax:.2f}")
            with col3:
                st.metric("Total", f"${total:.2f}")

            # User information
            st.markdown("#### User Information")
            col1, col2, col3 = st.columns(3)

            with col1:
                customer_name = st.text_input("User Name (Optional)", placeholder="Walk-in user")
            with col2:
                table_number = st.text_input("Table/Order Number (Optional)", placeholder="Table 5")
            with col3:
                payment_method = st.selectbox("Payment Method", ["cash", "credit_card", "debit_card", "mobile"])

            # Action buttons
            col1, col2, col3 = st.columns(3)

            with col1:
                if st.button("💳 Complete TaskCompletion", type="primary", use_container_width=True):
                    try:
                        # Create completion
                        completion = self.db_ops.create_sale(
                            items=st.session_state.current_sale_items,
                            customer_name=customer_name if customer_name else None,
                            table_number=table_number if table_number else None,
                            payment_method=payment_method
                        )

                        st.success(f"✅ TaskCompletion completed! Transaction ID: {completion.completion_id}")
                        st.balloons()

                        # Clear the current completion
                        st.session_state.current_sale_items = []
                        st.rerun()

                    except Exception as e:
                        st.error(f"Error completing completion: {e}")

            with col2:
                if st.button("🔄 Clear Items", use_container_width=True):
                    st.session_state.current_sale_items = []
                    st.rerun()

            with col3:
                if st.button("❌ Cancel TaskCompletion", type="secondary", use_container_width=True):
                    st.session_state.current_sale_items = []
                    st.info("TaskCompletion cancelled")
                    st.rerun()

        else:
            st.info("No items in current completion. Add tasks to begin.")

    def _render_transaction_history(self):
        """Render transaction history."""
        st.markdown("### Transaction History")

        # Date filter
        col1, col2, col3 = st.columns(3)

        with col1:
            date_filter = st.selectbox(
                "Date Range",
                ["Today", "Yesterday", "Last 7 Days", "Last 30 Days", "Custom"]
            )

        if date_filter == "Custom":
            with col2:
                start_date = st.date_input("Start Date", datetime.now() - timedelta(days=7))
            with col3:
                end_date = st.date_input("End Date", datetime.now())
        else:
            # Calculate date range
            if date_filter == "Today":
                start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                end_date = datetime.now()
            elif date_filter == "Yesterday":
                start_date = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                end_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            elif date_filter == "Last 7 Days":
                start_date = datetime.now() - timedelta(days=7)
                end_date = datetime.now()
            else:  # Last 30 Days
                start_date = datetime.now() - timedelta(days=30)
                end_date = datetime.now()

        # Get completions
        completions = self.db_ops.get_sales_by_date_range(start_date, end_date + timedelta(days=1))

        if completions:
            # Create dataframe
            sales_data = []
            for completion in completions:
                items_count = len(completion.items)
                items_preview = ", ".join([f"{item.count}x {item.task.name}" for item in completion.items[:2]])
                if items_count > 2:
                    items_preview += f" +{items_count - 2} more"

                sales_data.append({
                    "Date": completion.created_at.strftime("%Y-%m-%d"),
                    "Time": completion.created_at.strftime("%H:%M"),
                    "ID": completion.completion_id[-8:],
                    "User": completion.customer_name or "Walk-in",
                    "Items": items_preview,
                    "Total": f"${completion.completion_score:.2f}",
                    "Payment": completion.payment_method,
                    "Status": completion.status
                })

            df = pd.DataFrame(sales_data)

            # Display with selection
            selected = st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                selection_mode="single-row",
                on_select="rerun"
            )

            # Show details for selected transaction
            if selected.selection.rows:
                selected_row = selected.selection.rows[0]
                selected_sale = completions[selected_row]
                self._show_transaction_details(selected_sale)

            # Summary statistics
            st.markdown("#### Period Summary")
            col1, col2, col3, col4 = st.columns(4)

            total_revenue = sum(completion.completion_score for completion in completions)
            total_transactions = len(completions)
            avg_transaction = total_revenue / total_transactions if total_transactions > 0 else 0

            with col1:
                st.metric("Total Productivity", f"${total_revenue:.2f}")
            with col2:
                st.metric("Transactions", total_transactions)
            with col3:
                st.metric("Average TaskCompletion", f"${avg_transaction:.2f}")
            with col4:
                total_items = sum(len(completion.items) for completion in completions)
                st.metric("Items Sold", total_items)

        else:
            st.info("No transactions found for the selected date range")

    def _show_transaction_details(self, completion):
        """Show detailed transaction information."""
        st.markdown(f"### Transaction Details: {completion.completion_id}")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Transaction Info:**")
            st.write(f"- Date: {completion.created_at.strftime('%Y-%m-%d %H:%M')}")
            st.write(f"- User: {completion.customer_name or 'Walk-in'}")
            if completion.table_number:
                st.write(f"- Table/Order: {completion.table_number}")
            st.write(f"- Payment: {completion.payment_method}")
            st.write(f"- Status: {completion.status}")

        with col2:
            st.markdown("**Financial Summary:**")
            st.write(f"- Subtotal: ${(completion.completion_score - completion.tax_amount):.2f}")
            st.write(f"- Tax: ${completion.tax_amount:.2f}")
            if completion.discount_amount > 0:
                st.write(f"- Discount: ${completion.discount_amount:.2f}")
            st.write(f"- **Total: ${completion.completion_score:.2f}**")

        # Items details
        st.markdown("**Items:**")
        items_data = []
        for item in completion.items:
            items_data.append({
                "Task": item.task.name,
                "Quantity": item.count,
                "Unit Price": f"${item.unit_priority_score:.2f}",
                "Subtotal": f"${item.subtotal:.2f}"
            })

        df = pd.DataFrame(items_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

    def _render_receipt_viewer(self):
        """Render receipt viewer and printer."""
        st.markdown("### Receipt Viewer")

        # Transaction ID input
        completion_id = st.text_input("Enter Transaction ID", placeholder="TXN-20240101-ABC123")

        if st.button("Load Receipt", type="primary"):
            if completion_id:
                completion = self.db_ops.get_sale(completion_id=completion_id)
                if completion:
                    self._display_receipt(completion)
                else:
                    st.error("Transaction not found")
            else:
                st.error("Please enter a transaction ID")

    def _display_receipt(self, completion):
        """Display a formatted receipt."""
        receipt_html = f"""
        <div style="background: white; padding: 20px; border: 1px solid #ddd; max-width: 400px; margin: auto; font-family: monospace;">
            <h2 style="text-align: center;">VoiceTask</h2>
            <p style="text-align: center;">123 Main Street<br>City, State 12345<br>Tel: (555) 123-4567</p>
            <hr>
            <p><strong>Transaction ID:</strong> {completion.completion_id}</p>
            <p><strong>Date:</strong> {completion.created_at.strftime('%Y-%m-%d %H:%M')}</p>
            <p><strong>User:</strong> {completion.customer_name or 'Walk-in'}</p>
            {'<p><strong>Table:</strong> ' + completion.table_number + '</p>' if completion.table_number else ''}
            <hr>
            <table style="width: 100%;">
        """

        for item in completion.items:
            receipt_html += f"""
                <tr>
                    <td>{item.count}x {item.task.name}</td>
                    <td style="text-align: right;">${item.subtotal:.2f}</td>
                </tr>
            """

        subtotal = completion.completion_score - completion.tax_amount
        receipt_html += f"""
            </table>
            <hr>
            <table style="width: 100%;">
                <tr>
                    <td>Subtotal:</td>
                    <td style="text-align: right;">${subtotal:.2f}</td>
                </tr>
                <tr>
                    <td>Tax:</td>
                    <td style="text-align: right;">${completion.tax_amount:.2f}</td>
                </tr>
                <tr style="font-weight: bold;">
                    <td>TOTAL:</td>
                    <td style="text-align: right;">${completion.completion_score:.2f}</td>
                </tr>
            </table>
            <hr>
            <p style="text-align: center;">Payment: {completion.payment_method.upper()}</p>
            <p style="text-align: center; font-size: 0.9em; margin-top: 20px;">Thank you for your business!</p>
            <p style="text-align: center; font-size: 0.8em;">Powered by VoiceTask</p>
        </div>
        """

        st.markdown(receipt_html, unsafe_allow_html=True)

        # Download button
        if st.button("🖨️ Print Receipt", use_container_width=True):
            st.info("Receipt sent to printer (simulation)")

    def _render_refunds(self):
        """Render refund interface."""
        st.markdown("### Process Refund")

        st.warning("⚠️ Refunds require manager approval")

        # Transaction lookup
        completion_id = st.text_input("Transaction ID for Refund", placeholder="TXN-20240101-ABC123")

        if st.button("Look Up Transaction"):
            if completion_id:
                completion = self.db_ops.get_sale(completion_id=completion_id)
                if completion:
                    st.success("Transaction found!")
                    self._show_transaction_details(completion)

                    # Refund form
                    st.markdown("#### Refund Details")
                    refund_type = st.radio("Refund Type", ["Full Refund", "Partial Refund"])

                    if refund_type == "Full Refund":
                        refund_amount = completion.completion_score
                        st.info(f"Full refund amount: ${refund_amount:.2f}")
                    else:
                        refund_amount = st.number_input(
                            "Refund Amount",
                            min_value=0.01,
                            max_value=completion.completion_score,
                            value=completion.completion_score / 2
                        )

                    reason = st.text_area("Refund Reason", placeholder="User request, damaged task, etc.")

                    if st.button("Process Refund", type="primary", use_container_width=True):
                        if reason:
                            st.success(f"✅ Refund of ${refund_amount:.2f} processed successfully")
                            st.info(f"Refund ID: REF-{datetime.now().strftime('%Y%m%d')}-{completion_id[-6:]}")
                        else:
                            st.error("Please provide a refund reason")
                else:
                    st.error("Transaction not found")
            else:
                st.error("Please enter a transaction ID")