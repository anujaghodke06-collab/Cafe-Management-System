
import sqlite3
from pathlib import Path

# Get the project folder location
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "cafe.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def create_tables():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS menu (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            total_amount REAL NOT NULL,
            order_status TEXT DEFAULT 'Pending',
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(order_id),
            FOREIGN KEY (item_id) REFERENCES menu(item_id)
        )
    """)

    # Add initial menu items only when the menu is empty
    cursor.execute("SELECT COUNT(*) FROM menu")
    menu_count = cursor.fetchone()[0]

    if menu_count == 0:
        menu_items = [
            ("Cappuccino", 120, "Coffee"),
            ("Cold Coffee", 150, "Beverages"),
            ("Veg Sandwich", 100, "Snacks"),
            ("Margherita Pizza", 220, "Pizza"),
            ("Chocolate Cake", 130, "Desserts"),
            ("French Fries", 90, "Snacks")
        ]

        cursor.executemany("""
            INSERT INTO menu (item_name, price, category)
            VALUES (?, ?, ?)
        """, menu_items)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    create_tables()
    print("Cafe database and tables created successfully!")
    print("Six menu items are ready.")

