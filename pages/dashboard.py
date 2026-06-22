import streamlit as st
import pandas as pd
from utils.database import get_connection
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

def show():
    st.title("📊 Dashboard")
    st.markdown(f"**Welcome, {st.session_state.user['full_name']}!** &nbsp;&nbsp; Role: `{st.session_state.user['role']}`")
    st.markdown("---")

    conn = get_connection()
    c = conn.cursor()

    # KPI Cards
    c.execute("SELECT COUNT(*) FROM orders")
    total_orders = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM orders WHERE status='Pending'")
    pending_orders = c.fetchone()[0]
    c.execute("SELECT COALESCE(SUM(final_amount),0) FROM orders WHERE payment_status='Paid'")
    total_revenue = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM customers")
    total_customers = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM products WHERE stock <= min_stock")
    low_stock = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM orders WHERE status='Dispatched'")
    dispatched = c.fetchone()[0]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📦 Total Orders", total_orders, f"{pending_orders} Pending")
    col2.metric("💰 Revenue (Paid)", f"₹{total_revenue:,.0f}")
    col3.metric("👥 Customers", total_customers)
    col4.metric("⚠️ Low Stock Items", low_stock, delta_color="inverse")

    st.markdown("")

    col5, col6 = st.columns(2)

    # Orders by status pie chart
    c.execute("SELECT status, COUNT(*) as cnt FROM orders GROUP BY status")
    status_data = c.fetchall()
    if status_data:
        df_status = pd.DataFrame(status_data, columns=['Status', 'Count'])
        fig1 = px.pie(df_status, names='Status', values='Count',
                      title='Orders by Status',
                      color_discrete_sequence=px.colors.qualitative.Set3)
        fig1.update_layout(height=300, margin=dict(t=40, b=0, l=0, r=0))
        col5.plotly_chart(fig1, use_container_width=True)

    # Last 7 days orders bar chart
    dates = [(datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(6, -1, -1)]
    daily_counts = []
    for d in dates:
        c.execute("SELECT COUNT(*) FROM orders WHERE DATE(order_date)=?", (d,))
        daily_counts.append(c.fetchone()[0])

    df_daily = pd.DataFrame({'Date': [d[5:] for d in dates], 'Orders': daily_counts})
    fig2 = px.bar(df_daily, x='Date', y='Orders', title='Last 7 Days Orders',
                  color='Orders', color_continuous_scale='Blues')
    fig2.update_layout(height=300, margin=dict(t=40, b=0, l=0, r=0))
    col6.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    col7, col8 = st.columns(2)

    # Recent Orders
    with col7:
        st.subheader("🕐 Recent Orders")
        c.execute('''SELECT o.order_number, cu.name, o.final_amount, o.status, o.order_date
                     FROM orders o JOIN customers cu ON o.customer_id=cu.id
                     ORDER BY o.created_at DESC LIMIT 5''')
        recent = c.fetchall()
        if recent:
            df_recent = pd.DataFrame(recent, columns=['Order#', 'Customer', 'Amount', 'Status', 'Date'])
            df_recent['Amount'] = df_recent['Amount'].apply(lambda x: f"₹{x:,.0f}")
            st.dataframe(df_recent, use_container_width=True, hide_index=True)
        else:
            st.info("No orders yet")

    # Low stock alert
    with col8:
        st.subheader("⚠️ Low Stock Alert")
        c.execute('''SELECT name, code, stock, min_stock FROM products
                     WHERE stock <= min_stock ORDER BY stock ASC LIMIT 5''')
        low_items = c.fetchall()
        if low_items:
            df_low = pd.DataFrame(low_items, columns=['Product', 'Code', 'Stock', 'Min Stock'])
            st.dataframe(df_low, use_container_width=True, hide_index=True)
        else:
            st.success("✅ All items adequately stocked")

    conn.close()
