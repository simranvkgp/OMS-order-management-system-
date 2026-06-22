import streamlit as st
import pandas as pd
from utils.database import get_connection

def show():
    st.title("🏭 Stock / Inventory")
    tab1, tab2, tab3 = st.tabs(["📊 Stock Status", "📥 Stock IN", "📋 Transactions"])

    with tab1:
        stock_status()
    with tab2:
        stock_in()
    with tab3:
        transactions()


def stock_status():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''SELECT p.code, p.name, ca.name as category, p.stock, p.min_stock,
                        p.mrp, p.selling_price
                 FROM products p LEFT JOIN categories ca ON p.category_id=ca.id
                 ORDER BY p.stock ASC''')
    products = c.fetchall()
    conn.close()

    col1, col2, col3 = st.columns(3)
    total_items = len(products)
    low_stock = sum(1 for p in products if p['stock'] <= p['min_stock'])
    out_of_stock = sum(1 for p in products if p['stock'] == 0)
    col1.metric("Total Products", total_items)
    col2.metric("⚠️ Low Stock", low_stock)
    col3.metric("❌ Out of Stock", out_of_stock)

    filter_opt = st.radio("Show", ["All", "Low Stock", "Out of Stock"], horizontal=True)

    if filter_opt == "Low Stock":
        filtered = [p for p in products if 0 < p['stock'] <= p['min_stock']]
    elif filter_opt == "Out of Stock":
        filtered = [p for p in products if p['stock'] == 0]
    else:
        filtered = products

    if filtered:
        df = pd.DataFrame([dict(p) for p in filtered])
        df.columns = ['Code', 'Name', 'Category', 'Stock', 'Min Stock', 'MRP', 'Sell Price']
        df['MRP'] = df['MRP'].apply(lambda x: f"₹{x:.2f}")
        df['Sell Price'] = df['Sell Price'].apply(lambda x: f"₹{x:.2f}")
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No items in this category")


def stock_in():
    st.subheader("📥 Add Stock (Purchase / Receipt)")
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, code, stock FROM products ORDER BY name")
    products = c.fetchall()
    conn.close()

    if not products:
        st.info("No products found")
        return

    with st.form("stock_in_form"):
        prod_map = {f"{p['name']} ({p['code']}) | Current: {p['stock']}": p['id'] for p in products}
        sel = st.selectbox("Product*", list(prod_map.keys()))
        qty = st.number_input("Quantity to Add*", min_value=1, value=1)
        ref = st.text_input("Reference (PO/Challan No.)")
        notes = st.text_area("Notes")

        submitted = st.form_submit_button("✅ Add Stock", type="primary")
        if submitted:
            prod_id = prod_map[sel]
            conn2 = get_connection()
            conn2.execute("UPDATE products SET stock=stock+? WHERE id=?", (qty, prod_id))
            conn2.execute('''INSERT INTO stock_transactions (product_id, transaction_type, quantity, reference, notes, created_by)
                             VALUES (?,?,?,?,?,?)''',
                         (prod_id, 'IN', qty, ref, notes, st.session_state.user['id']))
            conn2.commit()
            conn2.close()
            st.success(f"✅ {qty} units added to stock!")
            st.rerun()


def transactions():
    st.subheader("📋 Stock Transaction History")
    conn = get_connection()
    c = conn.cursor()
    c.execute('''SELECT st.created_at, p.name, p.code, st.transaction_type, st.quantity,
                        st.reference, st.notes, u.full_name
                 FROM stock_transactions st
                 JOIN products p ON st.product_id=p.id
                 LEFT JOIN users u ON st.created_by=u.id
                 ORDER BY st.created_at DESC LIMIT 100''')
    txns = c.fetchall()
    conn.close()

    if txns:
        df = pd.DataFrame(txns, columns=['Date', 'Product', 'Code', 'Type', 'Qty', 'Reference', 'Notes', 'By'])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No transactions found")
