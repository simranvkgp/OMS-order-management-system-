import streamlit as st
import pandas as pd
from utils.database import get_connection, get_next_order_number
from datetime import date

def show():
    st.title("📦 Orders Management")

    tab1, tab2, tab3 = st.tabs(["📋 All Orders", "➕ New Order", "🔍 Order Detail"])

    with tab1:
        show_orders_list()

    with tab2:
        create_order()

    with tab3:
        order_detail()


def show_orders_list():
    conn = get_connection()
    c = conn.cursor()

    col1, col2, col3 = st.columns(3)
    status_filter = col1.selectbox("Filter by Status", ["All", "Pending", "Confirmed", "Processing", "Dispatched", "Delivered", "Cancelled"])
    payment_filter = col2.selectbox("Payment Status", ["All", "Paid", "Unpaid", "Partial"])
    search = col3.text_input("🔍 Search Customer / Order#")

    query = '''SELECT o.id, o.order_number, cu.name as customer, o.order_date,
                      o.final_amount, o.status, o.payment_status
               FROM orders o JOIN customers cu ON o.customer_id=cu.id
               WHERE 1=1'''
    params = []

    if status_filter != "All":
        query += " AND o.status=?"
        params.append(status_filter)
    if payment_filter != "All":
        query += " AND o.payment_status=?"
        params.append(payment_filter)
    if search:
        query += " AND (cu.name LIKE ? OR o.order_number LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    query += " ORDER BY o.created_at DESC"
    c.execute(query, params)
    orders = c.fetchall()
    conn.close()

    if orders:
        df = pd.DataFrame(orders, columns=['ID', 'Order#', 'Customer', 'Date', 'Amount', 'Status', 'Payment'])
        df['Amount'] = df['Amount'].apply(lambda x: f"₹{x:,.2f}")

        st.dataframe(df.drop('ID', axis=1), use_container_width=True, hide_index=True)
        st.caption(f"Total {len(orders)} orders found")

        # Status update
        st.markdown("---")
        st.subheader("Update Order Status")
        order_ids = {f"{o['order_number']} - {o['customer']}": o['id'] for o in orders}
        sel = st.selectbox("Select Order", list(order_ids.keys()))
        new_status = st.selectbox("New Status", ["Pending", "Confirmed", "Processing", "Dispatched", "Delivered", "Cancelled"])
        new_payment = st.selectbox("Payment Status", ["Unpaid", "Partial", "Paid"])

        if st.button("✅ Update Status", type="primary"):
            conn2 = get_connection()
            conn2.execute("UPDATE orders SET status=?, payment_status=? WHERE id=?",
                          (new_status, new_payment, order_ids[sel]))
            conn2.commit()
            conn2.close()
            st.success("Order updated!")
            st.rerun()
    else:
        st.info("No orders found")


def create_order():
    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT id, name FROM customers ORDER BY name")
    customers = c.fetchall()
    c.execute("SELECT id, name, code, selling_price, stock FROM products WHERE active=1 AND stock>0 ORDER BY name")
    products = c.fetchall()
    conn.close()

    if not customers:
        st.warning("Please add customers first!")
        return
    if not products:
        st.warning("No products available in stock!")
        return

    st.subheader("Create New Order")

    col1, col2 = st.columns(2)
    customer_map = {f"{c['name']}": c['id'] for c in customers}
    sel_customer = col1.selectbox("Customer*", list(customer_map.keys()))
    order_date = col2.date_input("Order Date*", value=date.today())

    col3, col4 = st.columns(2)
    delivery_date = col3.date_input("Delivery Date", value=None)
    notes = col4.text_input("Notes")

    st.markdown("#### 📚 Add Items")

    if 'order_items' not in st.session_state:
        st.session_state.order_items = []

    product_map = {f"{p['name']} ({p['code']}) - ₹{p['selling_price']}": p for p in products}

    col_a, col_b, col_c, col_d = st.columns([3, 1, 1, 1])
    sel_product_name = col_a.selectbox("Product", list(product_map.keys()), key="add_prod")
    sel_product = product_map[sel_product_name]
    qty = col_b.number_input("Qty", min_value=1, max_value=int(sel_product['stock']), value=1, key="add_qty")
    price = col_c.number_input("Price", value=float(sel_product['selling_price']), key="add_price")
    disc = col_d.number_input("Disc%", min_value=0.0, max_value=100.0, value=0.0, step=0.5, key="add_disc")

    if st.button("➕ Add Item"):
        total = qty * price * (1 - disc/100)
        st.session_state.order_items.append({
            'product_id': sel_product['id'],
            'product_name': sel_product['name'],
            'code': sel_product['code'],
            'quantity': qty,
            'unit_price': price,
            'discount_pct': disc,
            'total': round(total, 2)
        })
        st.rerun()

    if st.session_state.order_items:
        df_items = pd.DataFrame(st.session_state.order_items)
        st.dataframe(df_items[['product_name', 'code', 'quantity', 'unit_price', 'discount_pct', 'total']],
                     use_container_width=True, hide_index=True)

        subtotal = sum(i['total'] for i in st.session_state.order_items)
        col_x, col_y, col_z = st.columns(3)
        discount_amt = col_x.number_input("Extra Discount (₹)", min_value=0.0, value=0.0)
        tax_amt = col_y.number_input("Tax/GST (₹)", min_value=0.0, value=0.0)
        final = subtotal - discount_amt + tax_amt
        col_z.metric("Final Amount", f"₹{final:,.2f}")

        payment_mode = st.selectbox("Payment Mode", ["Credit", "Cash", "NEFT", "UPI", "Cheque"])
        payment_status = st.selectbox("Payment Status", ["Unpaid", "Partial", "Paid"])

        col_btn1, col_btn2 = st.columns(2)
        if col_btn1.button("🗑️ Clear Items"):
            st.session_state.order_items = []
            st.rerun()

        if col_btn2.button("✅ Place Order", type="primary"):
            conn2 = get_connection()
            order_num = get_next_order_number()
            c2 = conn2.cursor()
            c2.execute('''INSERT INTO orders (order_number, customer_id, order_date, delivery_date,
                                              total_amount, discount, tax, final_amount,
                                              payment_status, payment_mode, notes, created_by, status)
                          VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                       (order_num, customer_map[sel_customer], str(order_date),
                        str(delivery_date) if delivery_date else None,
                        subtotal, discount_amt, tax_amt, final,
                        payment_status, payment_mode, notes,
                        st.session_state.user['id'], 'Pending'))
            order_id = c2.lastrowid

            for item in st.session_state.order_items:
                c2.execute('''INSERT INTO order_items (order_id, product_id, quantity, unit_price, discount_pct, total)
                              VALUES (?,?,?,?,?,?)''',
                           (order_id, item['product_id'], item['quantity'],
                            item['unit_price'], item['discount_pct'], item['total']))
                # Reduce stock
                c2.execute("UPDATE products SET stock=stock-? WHERE id=?",
                           (item['quantity'], item['product_id']))
                c2.execute('''INSERT INTO stock_transactions (product_id, transaction_type, quantity, reference, created_by)
                              VALUES (?,?,?,?,?)''',
                           (item['product_id'], 'OUT', item['quantity'], order_num, st.session_state.user['id']))

            conn2.commit()
            conn2.close()
            st.session_state.order_items = []
            st.success(f"✅ Order {order_num} placed successfully!")
            st.rerun()
    else:
        st.info("Add items to the order above")


def order_detail():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''SELECT o.id, o.order_number, cu.name FROM orders o
                 JOIN customers cu ON o.customer_id=cu.id ORDER BY o.created_at DESC''')
    orders = c.fetchall()
    conn.close()

    if not orders:
        st.info("No orders found")
        return

    order_map = {f"{o['order_number']} - {o['name']}": o['id'] for o in orders}
    sel = st.selectbox("Select Order", list(order_map.keys()))

    conn2 = get_connection()
    c2 = conn2.cursor()
    c2.execute('''SELECT o.*, cu.name as cname, cu.phone, cu.address, cu.city, cu.gst_number
                  FROM orders o JOIN customers cu ON o.customer_id=cu.id WHERE o.id=?''',
               (order_map[sel],))
    order = c2.fetchone()

    c2.execute('''SELECT oi.*, p.name as pname, p.code FROM order_items oi
                  JOIN products p ON oi.product_id=p.id WHERE oi.order_id=?''',
               (order_map[sel],))
    items = c2.fetchall()
    conn2.close()

    if order:
        col1, col2, col3 = st.columns(3)
        col1.info(f"**Order:** {order['order_number']}\n\n**Date:** {order['order_date']}")
        col2.info(f"**Customer:** {order['cname']}\n\n**Phone:** {order['phone']}")
        col3.info(f"**Status:** {order['status']}\n\n**Payment:** {order['payment_status']}")

        st.markdown("#### Items")
        if items:
            df = pd.DataFrame(items, columns=[d[0] for d in items[0].keys() if True])
            display_cols = ['pname', 'code', 'quantity', 'unit_price', 'discount_pct', 'total']
            df_show = pd.DataFrame({
                'Product': [i['pname'] for i in items],
                'Code': [i['code'] for i in items],
                'Qty': [i['quantity'] for i in items],
                'Price': [f"₹{i['unit_price']:.2f}" for i in items],
                'Disc%': [f"{i['discount_pct']:.1f}%" for i in items],
                'Total': [f"₹{i['total']:.2f}" for i in items],
            })
            st.dataframe(df_show, use_container_width=True, hide_index=True)

        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Subtotal", f"₹{order['total_amount']:,.2f}")
        col_b.metric("Discount", f"₹{order['discount']:,.2f}")
        col_c.metric("**Final Amount**", f"₹{order['final_amount']:,.2f}")

        # PDF Download
        st.markdown("---")
        if st.button("📄 Generate Invoice PDF"):
            from utils.pdf_gen import generate_invoice_pdf
            from utils.database import get_next_invoice_number, get_connection as gc
            conn3 = gc()
            # Create invoice if not exists
            conn3.execute('''INSERT OR IGNORE INTO invoices
                            (invoice_number, order_id, invoice_date, amount, total_amount, status)
                            VALUES (?,?,DATE('now'),?,?,'Unpaid')''',
                         (get_next_invoice_number(), order['id'],
                          order['final_amount'], order['final_amount']))
            conn3.commit()
            conn3.close()

            pdf_buffer = generate_invoice_pdf(order['id'])
            if pdf_buffer:
                st.download_button(
                    label="⬇️ Download Invoice PDF",
                    data=pdf_buffer,
                    file_name=f"Invoice_{order['order_number']}.pdf",
                    mime="application/pdf"
                )
