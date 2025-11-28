import sqlite3
import json
import os
import logging
from datetime import datetime

logger = logging.getLogger("database")

class Database:
    def __init__(self, db_path="grocery.db"):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        self.connect()
        self.create_tables()
        self.migrate_from_json()

    def connect(self):
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()

    def create_tables(self):
        # Products table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                name TEXT,
                price REAL,
                category TEXT,
                stock INTEGER,
                tags TEXT
            )
        """)

        # Orders table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                customer_name TEXT,
                timestamp TEXT,
                status TEXT,
                total_price REAL,
                order_type TEXT,
                items_summary TEXT
            )
        """)
        
        # Check if items_summary column exists in orders table (for migration)
        try:
            self.cursor.execute("SELECT items_summary FROM orders LIMIT 1")
        except sqlite3.OperationalError:
            # Column doesn't exist, add it
            try:
                self.cursor.execute("ALTER TABLE orders ADD COLUMN items_summary TEXT")
                logger.info("Added items_summary column to orders table.")
            except Exception as e:
                logger.error(f"Failed to add items_summary column: {e}")

        # Order Items table
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT,
                product_id TEXT,
                quantity INTEGER,
                price_at_time REAL,
                notes TEXT,
                FOREIGN KEY(order_id) REFERENCES orders(order_id),
                FOREIGN KEY(product_id) REFERENCES products(id)
            )
        """)
        self.conn.commit()

    def migrate_from_json(self):
        # Check if data exists
        self.cursor.execute("SELECT count(*) FROM products")
        if self.cursor.fetchone()[0] > 0:
            return  # Already migrated

        logger.info("Migrating data from JSON to SQLite...")

        # Migrate Catalog
        if os.path.exists("catalog.json"):
            with open("catalog.json", "r") as f:
                data = json.load(f)
                for category in data.get("categories", []):
                    cat_name = category["name"]
                    for item in category["items"]:
                        self.cursor.execute(
                            "INSERT INTO products (id, name, price, category, stock, tags) VALUES (?, ?, ?, ?, ?, ?)",
                            (
                                item["id"],
                                item["name"],
                                item["price"],
                                cat_name,
                                item["stock"],
                                json.dumps(item.get("tags", []))
                            )
                        )
        
        # Migrate Orders
        if os.path.exists("orders"):
            for f_name in os.listdir("orders"):
                if f_name.endswith(".json"):
                    path = os.path.join("orders", f_name)
                    try:
                        with open(path, "r") as f:
                            order = json.load(f)
                            
                            # Generate items summary
                            items_summary = ", ".join([f"{item['quantity']}x {item['name']}" for item in order["cart"]["items"]])
                            
                            self.cursor.execute(
                                "INSERT INTO orders (order_id, customer_name, timestamp, status, total_price, order_type, items_summary) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (
                                    order["order_id"],
                                    order["customer_name"],
                                    order["timestamp"],
                                    order["status"],
                                    order["cart"]["total_price"],
                                    order.get("order_type", "mixed"),
                                    items_summary
                                )
                            )
                            
                            for item in order["cart"]["items"]:
                                self.cursor.execute(
                                    "INSERT INTO order_items (order_id, product_id, quantity, price_at_time, notes) VALUES (?, ?, ?, ?, ?)",
                                    (
                                        order["order_id"],
                                        item["id"],
                                        item["quantity"],
                                        item["price"],
                                        item.get("notes", "")
                                    )
                                )
                    except Exception as e:
                        logger.error(f"Failed to migrate order {f_name}: {e}")
        
        self.conn.commit()
        logger.info("Migration complete.")

    # --- Product Methods ---
    def get_all_products(self):
        self.cursor.execute("SELECT * FROM products")
        return [dict(row) for row in self.cursor.fetchall()]

    def get_product(self, product_id):
        self.cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        row = self.cursor.fetchone()
        if row:
            d = dict(row)
            d['tags'] = json.loads(d['tags'])
            return d
        return None

    def update_stock(self, product_id, quantity_sold):
        self.cursor.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (quantity_sold, product_id))
        # Ensure non-negative
        self.cursor.execute("UPDATE products SET stock = 0 WHERE stock < 0 AND id = ?", (product_id,))
        self.conn.commit()
        return self.get_product(product_id)

    # --- Order Methods ---
    def create_order(self, order_data):
        # Generate items summary
        items_summary = ", ".join([f"{item['quantity']}x {item['name']}" for item in order_data["cart"]["items"]])

        self.cursor.execute(
            "INSERT INTO orders (order_id, customer_name, timestamp, status, total_price, order_type, items_summary) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                order_data["order_id"],
                order_data["customer_name"],
                order_data["timestamp"],
                order_data["status"],
                order_data["cart"]["total_price"],
                order_data["order_type"],
                items_summary
            )
        )
        
        for item in order_data["cart"]["items"]:
            self.cursor.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price_at_time, notes) VALUES (?, ?, ?, ?, ?)",
                (
                    order_data["order_id"],
                    item["id"],
                    item["quantity"],
                    item["price"],
                    item.get("notes", "")
                )
            )
        self.conn.commit()

    def get_user_orders(self, customer_name):
        self.cursor.execute("SELECT * FROM orders WHERE lower(customer_name) = lower(?) ORDER BY timestamp DESC", (customer_name,))
        orders = []
        for row in self.cursor.fetchall():
            order = dict(row)
            # Reconstruct cart structure for compatibility
            self.cursor.execute("SELECT * FROM order_items WHERE order_id = ?", (order["order_id"],))
            items = []
            for item_row in self.cursor.fetchall():
                item = dict(item_row)
                # Get product name
                prod = self.get_product(item["product_id"])
                items.append({
                    "id": item["product_id"],
                    "name": prod["name"] if prod else "Unknown",
                    "quantity": item["quantity"],
                    "price": item["price_at_time"],
                    "total": item["price_at_time"] * item["quantity"],
                    "notes": item["notes"]
                })
            
            order["cart"] = {
                "items": items,
                "total_price": order["total_price"]
            }
            orders.append(order)
        return orders

    def get_order(self, order_id):
        self.cursor.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
        row = self.cursor.fetchone()
        if not row:
            return None
        
        order = dict(row)
        self.cursor.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,))
        items = []
        for item_row in self.cursor.fetchall():
            item = dict(item_row)
            prod = self.get_product(item["product_id"])
            items.append({
                "id": item["product_id"],
                "name": prod["name"] if prod else "Unknown",
                "quantity": item["quantity"],
                "price": item["price_at_time"],
                "total": item["price_at_time"] * item["quantity"],
                "notes": item["notes"]
            })
        
        order["cart"] = {
            "items": items,
            "total_price": order["total_price"]
        }
        return order

    def update_order_status(self, order_id, new_status):
        self.cursor.execute("UPDATE orders SET status = ? WHERE order_id = ?", (new_status, order_id))
        self.conn.commit()
