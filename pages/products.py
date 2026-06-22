import streamlit as st
import pandas as pd
from utils.database import get_connection

def show():
    st.title("📚 Products / Book Catalog")
    tab1, tab2 = st.tabs(["📋 Product List", "➕ Add / Edit"])

    with tab1:
        show_products()
    with tab2:
        add_edit_product()


def show_products():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM categories ORDER BY name")
    cats = c.fetchall()

    search = st.text_input("🔍 Search product name, code, author")
    cat_filter = st.selectbox("Category", ["All"] + [c['name'] for c in cats])

    query = '''SELECT p.*, ca.name as category FROM products p
               LEFT JOIN categories ca ON p.category_id=ca.id WHERE 1=1'''
    params = []
    if search:
        query += " AND (p.name LIKE ? OR p.code LIKE ? OR p.author LIKE ?)"
        params.extend([f"%{search}%"]*3)
    if cat_filter != "All":
        query += " AND ca.name=?"
        params.append(cat_filter)
    query += " ORDER BY p.name"
    c.execute(query, params)
    products = c.fetchall()
    conn.close()

    if products:
        df = pd.DataFrame([dict(p) for p in products])
        display = df[['code','name','category','author','publisher','mrp','selling_price','stock','min_stock','active']].copy()
        display.columns = ['Code','Name','Category','Author','Publisher','MRP','Sell Price','Stock','Min Stock','Active']
        display['MRP'] = display['MRP'].apply(lambda x: f"₹{x:.2f}")
        display['Sell Price'] = display['Sell Price'].apply(lambda x: f"₹{x:.2f}")

        def highlight_low(row):
            if row['Stock'] <= row['Min Stock']:
                return ['background-color: #ffebee']*len(row)
            return ['']*len(row)

        st.dataframe(display, use_container_width=True, hide_index=True)
        st.caption(f"{len(products)} products | 🔴 Red = low stock")
    else:
        st.info("No products found")


def add_edit_product():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM categories ORDER BY name")
    cats = c.fetchall()
    c.execute("SELECT id, name, code FROM products ORDER BY name")
    products = c.fetchall()
    conn.close()

    mode = st.radio("Mode", ["Add New", "Edit Existing"], horizontal=True)

    edit_data = {}
    edit_id = None
    if mode == "Edit Existing" and products:
        prod_map = {f"{p['name']} ({p['code']})": p['id'] for p in products}
        sel = st.selectbox("Select Product", list(prod_map.keys()))
        edit_id = prod_map[sel]
        conn2 = get_connection()
        row = conn2.execute("SELECT * FROM products WHERE id=?", (edit_id,)).fetchone()
        conn2.close()
        if row:
            edit_data = dict(row)

    cat_map = {c['name']: c['id'] for c in cats}
    cat_names = list(cat_map.keys())

    with st.form("product_form"):
        col1, col2 = st.columns(2)
        code = col1.text_input("Product Code*", value=edit_data.get('code',''))
        name = col2.text_input("Product Name*", value=edit_data.get('name',''))
        author = col1.text_input("Author", value=edit_data.get('author',''))
        publisher = col2.text_input("Publisher", value=edit_data.get('publisher',''))
        isbn = col1.text_input("ISBN", value=edit_data.get('isbn',''))

        # Category selector
        default_cat_idx = 0
        if edit_data.get('category_id'):
            for i, (cn, cid) in enumerate(cat_map.items()):
                if cid == edit_data['category_id']:
                    default_cat_idx = i
                    break
        cat_sel = col2.selectbox("Category", cat_names, index=default_cat_idx)

        col3, col4, col5 = st.columns(3)
        mrp = col3.number_input("MRP (₹)*", min_value=0.0, value=float(edit_data.get('mrp', 0)))
        sell_price = col4.number_input("Selling Price (₹)*", min_value=0.0, value=float(edit_data.get('selling_price', 0)))
        stock = col5.number_input("Opening Stock", min_value=0, value=int(edit_data.get('stock', 0)))
        min_stock = st.number_input("Minimum Stock Alert", min_value=0, value=int(edit_data.get('min_stock', 5)))
        active = st.checkbox("Active", value=bool(edit_data.get('active', 1)))

        submitted = st.form_submit_button("💾 Save Product", type="primary")
        if submitted:
            if not code or not name:
                st.error("Code and Name are required!")
            else:
                conn3 = get_connection()
                if mode == "Add New" or not edit_id:
                    conn3.execute('''INSERT INTO products (code, name, author, publisher, isbn, category_id,
                                                           mrp, selling_price, stock, min_stock, active)
                                     VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
                                  (code, name, author, publisher, isbn, cat_map[cat_sel],
                                   mrp, sell_price, stock, min_stock, 1 if active else 0))
                    st.success("Product added!")
                else:
                    conn3.execute('''UPDATE products SET code=?, name=?, author=?, publisher=?, isbn=?,
                                     category_id=?, mrp=?, selling_price=?, min_stock=?, active=? WHERE id=?''',
                                  (code, name, author, publisher, isbn, cat_map[cat_sel],
                                   mrp, sell_price, min_stock, 1 if active else 0, edit_id))
                    st.success("Product updated!")
                conn3.commit()
                conn3.close()
                st.rerun()
