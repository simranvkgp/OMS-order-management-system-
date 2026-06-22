import streamlit as st
import pandas as pd
from utils.database import get_connection

def show():
    st.title("👥 Customers")
    tab1, tab2 = st.tabs(["📋 Customer List", "➕ Add / Edit"])

    with tab1:
        show_customers()
    with tab2:
        add_edit_customer()


def show_customers():
    conn = get_connection()
    c = conn.cursor()

    search = st.text_input("🔍 Search by name, phone or city")
    query = "SELECT * FROM customers WHERE 1=1"
    params = []
    if search:
        query += " AND (name LIKE ? OR phone LIKE ? OR city LIKE ?)"
        params.extend([f"%{search}%"]*3)
    query += " ORDER BY name"
    c.execute(query, params)
    custs = c.fetchall()
    conn.close()

    if custs:
        df = pd.DataFrame(custs, columns=[d[0] for d in custs[0].keys() if True])
        display = df[['id','name','phone','email','city','state','gst_number','credit_limit','balance']].copy()
        display.columns = ['ID','Name','Phone','Email','City','State','GST','Credit Limit','Balance']
        display['Credit Limit'] = display['Credit Limit'].apply(lambda x: f"₹{x:,.0f}")
        display['Balance'] = display['Balance'].apply(lambda x: f"₹{x:,.0f}")
        st.dataframe(display, use_container_width=True, hide_index=True)
        st.caption(f"{len(custs)} customers")
    else:
        st.info("No customers found")


def add_edit_customer():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM customers ORDER BY name")
    custs = c.fetchall()
    conn.close()

    mode = st.radio("Mode", ["Add New", "Edit Existing"], horizontal=True)

    edit_data = {}
    edit_id = None
    if mode == "Edit Existing" and custs:
        cust_map = {f"{c['name']} (ID:{c['id']})": c['id'] for c in custs}
        sel = st.selectbox("Select Customer", list(cust_map.keys()))
        edit_id = cust_map[sel]
        conn2 = get_connection()
        row = conn2.execute("SELECT * FROM customers WHERE id=?", (edit_id,)).fetchone()
        conn2.close()
        if row:
            edit_data = dict(row)

    with st.form("customer_form"):
        col1, col2 = st.columns(2)
        name = col1.text_input("Name*", value=edit_data.get('name',''))
        phone = col2.text_input("Phone", value=edit_data.get('phone',''))
        email = col1.text_input("Email", value=edit_data.get('email',''))
        gst = col2.text_input("GST Number", value=edit_data.get('gst_number',''))
        address = st.text_area("Address", value=edit_data.get('address',''))
        col3, col4, col5 = st.columns(3)
        city = col3.text_input("City", value=edit_data.get('city',''))
        state = col4.text_input("State", value=edit_data.get('state',''))
        pincode = col5.text_input("Pincode", value=edit_data.get('pincode',''))
        credit_limit = st.number_input("Credit Limit (₹)", min_value=0.0,
                                        value=float(edit_data.get('credit_limit', 0)))

        submitted = st.form_submit_button("💾 Save Customer", type="primary")
        if submitted:
            if not name:
                st.error("Name is required!")
            else:
                conn3 = get_connection()
                if mode == "Add New" or not edit_id:
                    conn3.execute('''INSERT INTO customers (name, phone, email, gst_number, address, city, state, pincode, credit_limit)
                                     VALUES (?,?,?,?,?,?,?,?,?)''',
                                  (name, phone, email, gst, address, city, state, pincode, credit_limit))
                    st.success("Customer added!")
                else:
                    conn3.execute('''UPDATE customers SET name=?, phone=?, email=?, gst_number=?,
                                     address=?, city=?, state=?, pincode=?, credit_limit=? WHERE id=?''',
                                  (name, phone, email, gst, address, city, state, pincode, credit_limit, edit_id))
                    st.success("Customer updated!")
                conn3.commit()
                conn3.close()
                st.rerun()
