import streamlit as st
import pandas as pd
from utils.database import get_connection, hash_password

def show():
    st.title("👤 User Management")

    if st.session_state.user['role'] != 'Admin':
        st.error("❌ Access Denied. Admin only.")
        return

    tab1, tab2 = st.tabs(["👥 User List", "➕ Add User"])

    with tab1:
        user_list()
    with tab2:
        add_user()


def user_list():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, username, full_name, role, email, active, created_at FROM users ORDER BY role, username")
    users = c.fetchall()
    conn.close()

    if users:
        df = pd.DataFrame(users, columns=['ID','Username','Full Name','Role','Email','Active','Created'])
        df['Active'] = df['Active'].apply(lambda x: '✅ Yes' if x else '❌ No')
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.subheader("Toggle User Status / Reset Password")
        user_map = {f"{u['username']} ({u['role']})": u['id'] for u in users}
        sel = st.selectbox("Select User", list(user_map.keys()))
        uid = user_map[sel]

        col1, col2 = st.columns(2)
        if col1.button("🔄 Toggle Active Status"):
            conn2 = get_connection()
            conn2.execute("UPDATE users SET active = CASE WHEN active=1 THEN 0 ELSE 1 END WHERE id=?", (uid,))
            conn2.commit()
            conn2.close()
            st.success("Status toggled!")
            st.rerun()

        new_pass = col2.text_input("New Password", type="password")
        if st.button("🔑 Reset Password") and new_pass:
            conn3 = get_connection()
            conn3.execute("UPDATE users SET password=? WHERE id=?", (hash_password(new_pass), uid))
            conn3.commit()
            conn3.close()
            st.success("Password reset!")
    else:
        st.info("No users found")


def add_user():
    st.subheader("Add New User")
    with st.form("add_user_form"):
        col1, col2 = st.columns(2)
        username = col1.text_input("Username*")
        password = col2.text_input("Password*", type="password")
        full_name = col1.text_input("Full Name*")
        email = col2.text_input("Email")
        role = st.selectbox("Role*", ["Admin", "Sales", "Warehouse", "Accounts"])

        submitted = st.form_submit_button("✅ Add User", type="primary")
        if submitted:
            if not username or not password or not full_name:
                st.error("Username, Password, and Full Name are required!")
            else:
                conn = get_connection()
                try:
                    conn.execute("INSERT INTO users (username, password, role, full_name, email) VALUES (?,?,?,?,?)",
                                 (username, hash_password(password), role, full_name, email))
                    conn.commit()
                    st.success(f"✅ User '{username}' created as {role}!")
                except Exception as e:
                    st.error(f"Error: Username may already exist. {str(e)}")
                finally:
                    conn.close()
