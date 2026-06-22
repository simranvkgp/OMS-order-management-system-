import streamlit as st
import pandas as pd
from utils.database import get_connection, get_next_invoice_number
from datetime import date, timedelta

def show():
    st.title("🧾 Invoices")
    tab1, tab2 = st.tabs(["📋 Invoice List", "➕ Generate Invoice"])

    with tab1:
        invoice_list()
    with tab2:
        generate_invoice()


def invoice_list():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''SELECT i.invoice_number, o.order_number, cu.name, i.invoice_date,
                        i.due_date, i.total_amount, i.status
                 FROM invoices i
                 JOIN orders o ON i.order_id=o.id
                 JOIN customers cu ON o.customer_id=cu.id
                 ORDER BY i.created_at DESC''')
    invoices = c.fetchall()
    conn.close()

    if invoices:
        df = pd.DataFrame(invoices, columns=['Invoice#','Order#','Customer','Date','Due Date','Amount','Status'])
        df['Amount'] = df['Amount'].apply(lambda x: f"₹{x:,.2f}")
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Update payment
        st.markdown("---")
        st.subheader("Mark Payment Received")
        conn2 = get_connection()
        c2 = conn2.cursor()
        c2.execute('''SELECT i.id, i.invoice_number, cu.name FROM invoices i
                      JOIN orders o ON i.order_id=o.id
                      JOIN customers cu ON o.customer_id=cu.id
                      WHERE i.status != 'Paid' ORDER BY i.invoice_date''')
        unpaid = c2.fetchall()
        conn2.close()

        if unpaid:
            inv_map = {f"{i['invoice_number']} - {i['name']}": i['id'] for i in unpaid}
            sel = st.selectbox("Select Invoice", list(inv_map.keys()))
            if st.button("✅ Mark as Paid", type="primary"):
                conn3 = get_connection()
                conn3.execute("UPDATE invoices SET status='Paid' WHERE id=?", (inv_map[sel],))
                conn3.commit()
                conn3.close()
                st.success("Invoice marked as Paid!")
                st.rerun()
        else:
            st.success("✅ All invoices are paid!")
    else:
        st.info("No invoices generated yet")


def generate_invoice():
    conn = get_connection()
    c = conn.cursor()
    # Orders without invoices
    c.execute('''SELECT o.id, o.order_number, cu.name, o.final_amount
                 FROM orders o
                 JOIN customers cu ON o.customer_id=cu.id
                 WHERE o.id NOT IN (SELECT order_id FROM invoices)
                 ORDER BY o.order_date''')
    orders = c.fetchall()
    conn.close()

    if not orders:
        st.info("All orders already have invoices generated.")
        return

    with st.form("gen_invoice_form"):
        st.subheader("Generate Invoice for Order")
        order_map = {f"{o['order_number']} - {o['name']} (₹{o['final_amount']:,.2f})": o for o in orders}
        sel = st.selectbox("Select Order*", list(order_map.keys()))

        col1, col2 = st.columns(2)
        inv_date = col1.date_input("Invoice Date", value=date.today())
        due_date = col2.date_input("Due Date", value=date.today() + timedelta(days=30))

        submitted = st.form_submit_button("🧾 Generate Invoice", type="primary")
        if submitted:
            order = order_map[sel]
            inv_num = get_next_invoice_number()
            conn2 = get_connection()
            conn2.execute('''INSERT INTO invoices (invoice_number, order_id, invoice_date, due_date,
                                                    amount, total_amount, status)
                             VALUES (?,?,?,?,?,?,'Unpaid')''',
                         (inv_num, order['id'], str(inv_date), str(due_date),
                          order['final_amount'], order['final_amount']))
            conn2.commit()
            conn2.close()
            st.success(f"✅ Invoice {inv_num} generated!")

            # PDF download option
            from utils.pdf_gen import generate_invoice_pdf
            pdf = generate_invoice_pdf(order['id'])
            if pdf:
                st.download_button("⬇️ Download PDF", data=pdf,
                                   file_name=f"{inv_num}.pdf", mime="application/pdf")
            st.rerun()
