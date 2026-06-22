import streamlit as st
import pandas as pd
from utils.database import get_connection
import plotly.express as px
import io

def show():
    st.title("📈 Reports & Analytics")
    tab1, tab2, tab3, tab4 = st.tabs(["💰 Sales Report", "📦 Order Report", "📚 Product Report", "👥 Customer Report"])

    with tab1:
        sales_report()
    with tab2:
        order_report()
    with tab3:
        product_report()
    with tab4:
        customer_report()


def to_excel(df, sheet_name='Sheet1'):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    buffer.seek(0)
    return buffer


def sales_report():
    st.subheader("💰 Sales Report")
    conn = get_connection()
    c = conn.cursor()

    col1, col2 = st.columns(2)
    date_from = col1.date_input("From Date")
    date_to = col2.date_input("To Date")

    c.execute('''SELECT o.order_date, o.order_number, cu.name as customer,
                        o.total_amount, o.discount, o.tax, o.final_amount,
                        o.payment_status, o.status
                 FROM orders o JOIN customers cu ON o.customer_id=cu.id
                 WHERE DATE(o.order_date) BETWEEN ? AND ?
                 ORDER BY o.order_date DESC''',
              (str(date_from), str(date_to)))
    rows = c.fetchall()
    conn.close()

    if rows:
        df = pd.DataFrame(rows, columns=['Date','Order#','Customer','Subtotal','Discount','Tax','Total','Payment','Status'])

        total_revenue = df['Total'].sum()
        paid_revenue = df[df['Payment']=='Paid']['Total'].sum()
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Total Orders", len(df))
        col_b.metric("Total Revenue", f"₹{total_revenue:,.2f}")
        col_c.metric("Collected (Paid)", f"₹{paid_revenue:,.2f}")

        df_display = df.copy()
        for col in ['Subtotal','Discount','Tax','Total']:
            df_display[col] = df_display[col].apply(lambda x: f"₹{x:,.2f}")
        st.dataframe(df_display, use_container_width=True, hide_index=True)

        # Chart
        df['Date'] = pd.to_datetime(df['Date'])
        daily = df.groupby('Date')['Total'].sum().reset_index()
        fig = px.line(daily, x='Date', y='Total', title='Daily Sales Trend', markers=True)
        st.plotly_chart(fig, use_container_width=True)

        # Excel Export
        excel_buf = to_excel(df, 'Sales Report')
        st.download_button("📥 Export to Excel", data=excel_buf,
                           file_name="sales_report.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        st.info("No data for selected date range")


def order_report():
    st.subheader("📦 Order Status Report")
    conn = get_connection()
    c = conn.cursor()
    c.execute('''SELECT o.order_number, cu.name, o.order_date, o.delivery_date,
                        o.status, o.payment_status, o.final_amount, o.payment_mode
                 FROM orders o JOIN customers cu ON o.customer_id=cu.id
                 ORDER BY o.created_at DESC''')
    rows = c.fetchall()
    conn.close()

    if rows:
        df = pd.DataFrame(rows, columns=['Order#','Customer','Order Date','Delivery Date',
                                          'Status','Payment','Amount','Mode'])

        # Status distribution
        fig = px.bar(df.groupby('Status').size().reset_index(name='Count'),
                     x='Status', y='Count', color='Status', title='Orders by Status')
        st.plotly_chart(fig, use_container_width=True)

        df['Amount'] = df['Amount'].apply(lambda x: f"₹{x:,.2f}")
        st.dataframe(df, use_container_width=True, hide_index=True)

        excel_buf = to_excel(df, 'Orders')
        st.download_button("📥 Export to Excel", data=excel_buf,
                           file_name="order_report.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        st.info("No orders found")


def product_report():
    st.subheader("📚 Product Sales Report")
    conn = get_connection()
    c = conn.cursor()
    c.execute('''SELECT p.name, p.code, SUM(oi.quantity) as qty_sold,
                        SUM(oi.total) as revenue, p.stock as current_stock
                 FROM order_items oi JOIN products p ON oi.product_id=p.id
                 GROUP BY p.id ORDER BY qty_sold DESC''')
    rows = c.fetchall()
    conn.close()

    if rows:
        df = pd.DataFrame(rows, columns=['Product','Code','Qty Sold','Revenue','Current Stock'])
        fig = px.bar(df.head(10), x='Product', y='Qty Sold', title='Top 10 Products by Sales')
        st.plotly_chart(fig, use_container_width=True)
        df['Revenue'] = df['Revenue'].apply(lambda x: f"₹{x:,.2f}")
        st.dataframe(df, use_container_width=True, hide_index=True)

        excel_buf = to_excel(df, 'Products')
        st.download_button("📥 Export to Excel", data=excel_buf,
                           file_name="product_report.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        st.info("No sales data found")


def customer_report():
    st.subheader("👥 Customer Report")
    conn = get_connection()
    c = conn.cursor()
    c.execute('''SELECT cu.name, cu.city, cu.state, COUNT(o.id) as total_orders,
                        COALESCE(SUM(o.final_amount),0) as total_spent,
                        cu.credit_limit
                 FROM customers cu LEFT JOIN orders o ON o.customer_id=cu.id
                 GROUP BY cu.id ORDER BY total_spent DESC''')
    rows = c.fetchall()
    conn.close()

    if rows:
        df = pd.DataFrame(rows, columns=['Customer','City','State','Orders','Total Spent','Credit Limit'])
        fig = px.bar(df.head(10), x='Customer', y='Total Spent', title='Top 10 Customers by Revenue')
        st.plotly_chart(fig, use_container_width=True)
        df['Total Spent'] = df['Total Spent'].apply(lambda x: f"₹{x:,.2f}")
        df['Credit Limit'] = df['Credit Limit'].apply(lambda x: f"₹{x:,.2f}")
        st.dataframe(df, use_container_width=True, hide_index=True)

        excel_buf = to_excel(df, 'Customers')
        st.download_button("📥 Export to Excel", data=excel_buf,
                           file_name="customer_report.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        st.info("No customers found")
