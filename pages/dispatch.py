import streamlit as st
import pandas as pd
from utils.database import get_connection
from datetime import date

def show():
    st.title("🚚 Dispatch Management")
    tab1, tab2 = st.tabs(["📋 Dispatch List", "➕ New Dispatch"])

    with tab1:
        dispatch_list()
    with tab2:
        new_dispatch()


def dispatch_list():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''SELECT d.id, o.order_number, cu.name, d.dispatch_date,
                        d.courier, d.tracking_number, d.boxes, d.weight,
                        u.full_name as dispatched_by
                 FROM dispatch d
                 JOIN orders o ON d.order_id=o.id
                 JOIN customers cu ON o.customer_id=cu.id
                 LEFT JOIN users u ON d.dispatch_by=u.id
                 ORDER BY d.created_at DESC''')
    dispatches = c.fetchall()
    conn.close()

    if dispatches:
        df = pd.DataFrame(dispatches, columns=['ID','Order#','Customer','Date','Courier',
                                               'Tracking#','Boxes','Weight(kg)','Dispatched By'])
        st.dataframe(df.drop('ID', axis=1), use_container_width=True, hide_index=True)
        st.caption(f"Total {len(dispatches)} dispatches")
    else:
        st.info("No dispatches recorded yet")


def new_dispatch():
    conn = get_connection()
    c = conn.cursor()
    # Only confirmed/processing orders
    c.execute('''SELECT o.id, o.order_number, cu.name FROM orders o
                 JOIN customers cu ON o.customer_id=cu.id
                 WHERE o.status IN ('Confirmed', 'Processing', 'Pending')
                 ORDER BY o.order_date''')
    orders = c.fetchall()
    conn.close()

    if not orders:
        st.info("No orders ready for dispatch. Please confirm orders first.")
        return

    with st.form("dispatch_form"):
        st.subheader("Create Dispatch Entry")
        order_map = {f"{o['order_number']} - {o['name']}": o['id'] for o in orders}
        sel_order = st.selectbox("Select Order*", list(order_map.keys()))

        col1, col2 = st.columns(2)
        dispatch_date = col1.date_input("Dispatch Date*", value=date.today())
        courier = col2.text_input("Courier / Transport*", placeholder="e.g. DTDC, BlueDart, Self")

        col3, col4 = st.columns(2)
        tracking = col3.text_input("Tracking Number")
        boxes = col4.number_input("No. of Boxes", min_value=1, value=1)

        col5, col6 = st.columns(2)
        weight = col5.number_input("Weight (kg)", min_value=0.0, value=0.0, step=0.5)
        notes = col6.text_input("Notes")

        submitted = st.form_submit_button("✅ Record Dispatch", type="primary")
        if submitted:
            if not courier:
                st.error("Courier is required!")
            else:
                order_id = order_map[sel_order]
                conn2 = get_connection()
                conn2.execute('''INSERT INTO dispatch (order_id, dispatch_date, courier, tracking_number,
                                                        weight, boxes, dispatch_by, notes)
                                 VALUES (?,?,?,?,?,?,?,?)''',
                             (order_id, str(dispatch_date), courier, tracking,
                              weight, boxes, st.session_state.user['id'], notes))
                conn2.execute("UPDATE orders SET status='Dispatched' WHERE id=?", (order_id,))
                conn2.commit()
                conn2.close()
                st.success("✅ Dispatch recorded and order status updated to Dispatched!")
                st.rerun()
