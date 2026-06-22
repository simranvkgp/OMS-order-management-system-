import streamlit as st
from utils.database import get_connection, hash_password

ROLE_PERMISSIONS = {
    'Admin': ['dashboard', 'orders', 'customers', 'products', 'stock', 'dispatch', 'invoices', 'reports', 'users'],
    'Sales': ['dashboard', 'orders', 'customers', 'products', 'invoices', 'reports'],
    'Warehouse': ['dashboard', 'orders', 'stock', 'dispatch', 'products'],
    'Accounts': ['dashboard', 'invoices', 'reports', 'orders', 'customers'],
}

def login(username, password):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=? AND active=1",
              (username, hash_password(password)))
    user = c.fetchone()
    conn.close()
    return user

def check_auth():
    if 'user' not in st.session_state or st.session_state.user is None:
        return False
    return True

def has_permission(module):
    if 'user' not in st.session_state:
        return False
    role = st.session_state.user['role']
    return module in ROLE_PERMISSIONS.get(role, [])

def logout():
    st.session_state.user = None
    st.session_state.page = 'login'
