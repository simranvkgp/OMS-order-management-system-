import sqlite3
import hashlib
import os

DB_PATH = "oms_data.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    conn = get_connection()
    c = conn.cursor()

    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL,
        full_name TEXT,
        email TEXT,
        active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # Customers table
    c.execute('''CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        email TEXT,
        address TEXT,
        city TEXT,
        state TEXT,
        pincode TEXT,
        gst_number TEXT,
        credit_limit REAL DEFAULT 0,
        balance REAL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # Categories table
    c.execute('''CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT
    )''')

    # Products table
    c.execute('''CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        category_id INTEGER,
        author TEXT,
        publisher TEXT,
        isbn TEXT,
        mrp REAL DEFAULT 0,
        selling_price REAL DEFAULT 0,
        stock INTEGER DEFAULT 0,
        min_stock INTEGER DEFAULT 5,
        unit TEXT DEFAULT 'Pcs',
        active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES categories(id)
    )''')

    # Orders table
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_number TEXT UNIQUE NOT NULL,
        customer_id INTEGER NOT NULL,
        order_date DATE DEFAULT CURRENT_DATE,
        delivery_date DATE,
        status TEXT DEFAULT 'Pending',
        total_amount REAL DEFAULT 0,
        discount REAL DEFAULT 0,
        tax REAL DEFAULT 0,
        final_amount REAL DEFAULT 0,
        payment_status TEXT DEFAULT 'Unpaid',
        payment_mode TEXT,
        notes TEXT,
        created_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (customer_id) REFERENCES customers(id),
        FOREIGN KEY (created_by) REFERENCES users(id)
    )''')

    # Order Items table
    c.execute('''CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        discount_pct REAL DEFAULT 0,
        total REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    )''')

    # Dispatch table
    c.execute('''CREATE TABLE IF NOT EXISTS dispatch (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        dispatch_date DATE DEFAULT CURRENT_DATE,
        courier TEXT,
        tracking_number TEXT,
        weight REAL,
        boxes INTEGER DEFAULT 1,
        dispatch_by INTEGER,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (order_id) REFERENCES orders(id),
        FOREIGN KEY (dispatch_by) REFERENCES users(id)
    )''')

    # Invoices table
    c.execute('''CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_number TEXT UNIQUE NOT NULL,
        order_id INTEGER NOT NULL,
        invoice_date DATE DEFAULT CURRENT_DATE,
        due_date DATE,
        amount REAL NOT NULL,
        tax_amount REAL DEFAULT 0,
        total_amount REAL NOT NULL,
        status TEXT DEFAULT 'Unpaid',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (order_id) REFERENCES orders(id)
    )''')

    # Stock transactions
    c.execute('''CREATE TABLE IF NOT EXISTS stock_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        transaction_type TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        reference TEXT,
        notes TEXT,
        created_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )''')

    conn.commit()

    # Insert default admin user
    try:
        c.execute("INSERT INTO users (username, password, role, full_name, email) VALUES (?, ?, ?, ?, ?)",
                  ('admin', hash_password('admin123'), 'Admin', 'System Admin', 'admin@oms.com'))
        c.execute("INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
                  ('sales1', hash_password('sales123'), 'Sales', 'Sales User'))
        c.execute("INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
                  ('warehouse1', hash_password('wh123'), 'Warehouse', 'Warehouse User'))
        c.execute("INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
                  ('accounts1', hash_password('acc123'), 'Accounts', 'Accounts User'))
        conn.commit()
    except:
        pass

    # Insert sample categories
    try:
        for cat in ['Textbooks', 'Fiction', 'Non-Fiction', 'Reference', 'Children']:
            c.execute("INSERT OR IGNORE INTO categories (name) VALUES (?)", (cat,))
        conn.commit()
    except:
        pass

    # Insert sample products
    try:
        sample_products = [
            ('BK001', 'Mathematics Class 10', 1, 'NCERT', 'NCERT', '978-81-7450-001', 250, 225, 100, 10),
            ('BK002', 'Science Class 10', 1, 'NCERT', 'NCERT', '978-81-7450-002', 280, 252, 80, 10),
            ('BK003', 'English Grammar', 3, 'Wren & Martin', 'S Chand', '978-81-219-0001', 350, 315, 60, 5),
            ('BK004', 'Harry Potter Vol 1', 2, 'J.K. Rowling', 'Bloomsbury', '978-0-7475-3269', 399, 359, 45, 5),
            ('BK005', 'General Knowledge 2025', 4, 'Various', 'Arihant', '978-93-131-1001', 199, 179, 120, 15),
        ]
        for p in sample_products:
            c.execute('''INSERT OR IGNORE INTO products 
                        (code, name, category_id, author, publisher, isbn, mrp, selling_price, stock, min_stock)
                        VALUES (?,?,?,?,?,?,?,?,?,?)''', p)
        conn.commit()
    except:
        pass

    # Sample customers
    try:
        sample_customers = [
            ('Ram Book Store', '9876543210', 'ram@books.com', '12 MG Road', 'Delhi', 'Delhi', '110001', 'GSTIN001', 50000),
            ('Shyam Stationery', '9876543211', 'shyam@stat.com', '45 Lal Bagh', 'Mumbai', 'Maharashtra', '400001', 'GSTIN002', 30000),
            ('City Library', '9876543212', 'city@lib.com', '7 Civil Lines', 'Lucknow', 'UP', '226001', 'GSTIN003', 100000),
        ]
        for cust in sample_customers:
            c.execute('''INSERT OR IGNORE INTO customers 
                        (name, phone, email, address, city, state, pincode, gst_number, credit_limit)
                        VALUES (?,?,?,?,?,?,?,?,?)''', cust)
        conn.commit()
    except:
        pass

    conn.close()

def get_next_order_number():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM orders")
    count = c.fetchone()[0]
    conn.close()
    return f"ORD-{2025001 + count}"

def get_next_invoice_number():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM invoices")
    count = c.fetchone()[0]
    conn.close()
    return f"INV-{2025001 + count}"
