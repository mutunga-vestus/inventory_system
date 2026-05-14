import sqlite3
from datetime import datetime

def get_db_connection():
    conn = sqlite3.connect('sales_inventory.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL,
        full_name TEXT,
        created_at TEXT
    )''')

    # Products Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT UNIQUE,
        name TEXT NOT NULL,
        category TEXT,
        quantity INTEGER DEFAULT 0,
        cost_price REAL,
        selling_price REAL,
        expiry_date TEXT,
        added_at TEXT
    )''')

    # Sales Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sale_id TEXT,
        product_id TEXT,
        product_name TEXT,
        quantity INTEGER,
        selling_price REAL,
        total REAL,
        profit REAL,
        sold_by TEXT,
        sold_at TEXT
    )''')

    # Insert default admin if not exists
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        cursor.execute('''
        INSERT INTO users (username, password, role, full_name, created_at)
        VALUES (?, ?, ?, ?, ?)
        ''', ('admin', 'admin123', 'admin', 'System Administrator', datetime.now().isoformat()))

    conn.commit()
    conn.close()

# Initialize when imported
init_database()
