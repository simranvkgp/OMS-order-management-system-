import streamlit as st
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from utils.database import init_db
from utils.auth import login, check_auth, has_permission, logout

# Page config
st.set_page_config(
    page_title="OMS - Order Management System",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize DB
init_db()

# Initialize session
if 'user' not in st.session_state:
    st.session_state.user = None
if 'page' not in st.session_state:
    st.session_state.page = 'login'

# --- Login Screen ---
def show_login():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
            <div style='text-align:center; padding: 20px;'>
                <h1 style='color:#1a237e; font-size:2.5rem;'>📚 OMS</h1>
                <h3 style='color:#555;'>Order Management System</h3>
                <p style='color:#888;'>Book Distributor & Publisher</p>
            </div>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            username = st.text_input("👤 Username", placeholder="Enter username")
            password = st.text_input("🔒 Password", type="password", placeholder="Enter password")
            submitted = st.form_submit_button("🚀 Login", type="primary", use_container_width=True)

            if submitted:
                user = login(username, password)
                if user:
                    st.session_state.user = dict(user)
                    st.session_state.page = 'dashboard'
                    st.rerun()
                else:
                    st.error("❌ Invalid username or password")

        st.markdown("""
            <div style='text-align:center; margin-top:20px; color:#888; font-size:0.8rem;'>
                <b>Default Logins:</b><br>
                Admin: admin / admin123 &nbsp;|&nbsp;
                Sales: sales1 / sales123<br>
                Warehouse: warehouse1 / wh123 &nbsp;|&nbsp;
                Accounts: accounts1 / acc123
            </div>
        """, unsafe_allow_html=True)


# --- Sidebar Navigation ---
def show_sidebar():
    with st.sidebar:
        st.markdown(f"""
            <div style='background: linear-gradient(135deg, #1a237e, #283593);
                        padding: 15px; border-radius: 10px; color: white; text-align:center; margin-bottom:15px;'>
                <h3 style='margin:0; font-size:1.2rem;'>📚 OMS</h3>
                <p style='margin:3px 0 0 0; font-size:0.75rem; opacity:0.8;'>Order Management System</p>
            </div>
        """, unsafe_allow_html=True)

        user = st.session_state.user
        st.markdown(f"""
            <div style='background:#e8eaf6; padding:10px; border-radius:8px; margin-bottom:15px;'>
                <b>👤 {user['full_name']}</b><br>
                <span style='color:#666; font-size:0.8rem;'>🔑 {user['role']}</span>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("### Navigation")

        pages = {
            'dashboard': ('📊', 'Dashboard'),
            'orders': ('📦', 'Orders'),
            'customers': ('👥', 'Customers'),
            'products': ('📚', 'Products'),
            'stock': ('🏭', 'Stock / Inventory'),
            'dispatch': ('🚚', 'Dispatch'),
            'invoices': ('🧾', 'Invoices'),
            'reports': ('📈', 'Reports'),
            'users': ('👤', 'User Management'),
        }

        for page_key, (icon, label) in pages.items():
            if has_permission(page_key):
                is_active = st.session_state.page == page_key
                btn_style = "primary" if is_active else "secondary"
                if st.button(f"{icon} {label}", key=f"nav_{page_key}",
                              type=btn_style, use_container_width=True):
                    st.session_state.page = page_key
                    st.rerun()

        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True, type="secondary"):
            logout()
            st.rerun()

        st.markdown("""
            <div style='text-align:center; color:#aaa; font-size:0.7rem; margin-top:20px;'>
                OMS v1.0 | SQLite + Streamlit
            </div>
        """, unsafe_allow_html=True)


# --- Main App ---
def main():
    if not check_auth():
        show_login()
        return

    show_sidebar()

    page = st.session_state.page

    if page == 'dashboard':
        from pages import dashboard
        dashboard.show()
    elif page == 'orders' and has_permission('orders'):
        from pages import orders
        orders.show()
    elif page == 'customers' and has_permission('customers'):
        from pages import customers
        customers.show()
    elif page == 'products' and has_permission('products'):
        from pages import products
        products.show()
    elif page == 'stock' and has_permission('stock'):
        from pages import stock
        stock.show()
    elif page == 'dispatch' and has_permission('dispatch'):
        from pages import dispatch
        dispatch.show()
    elif page == 'invoices' and has_permission('invoices'):
        from pages import invoices
        invoices.show()
    elif page == 'reports' and has_permission('reports'):
        from pages import reports
        reports.show()
    elif page == 'users' and has_permission('users'):
        from pages import users
        users.show()
    else:
        st.error("❌ You don't have permission to access this page.")


if __name__ == "__main__":
    main()
