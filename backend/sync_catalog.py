import json
import sqlite3
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("sync")

def sync_catalog():
    json_path = "catalog.json"
    db_path = "grocery.db"

    if not os.path.exists(json_path):
        logger.error(f"'{json_path}' not found.")
        return

    if not os.path.exists(db_path):
        logger.error(f"'{db_path}' not found. Run the agent or init_db.py first.")
        return

    logger.info(f"Reading from {json_path}...")
    try:
        with open(json_path, "r") as f:
            data = json.load(f)
    except Exception as e:
        logger.error(f"Failed to read JSON: {e}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    updated_count = 0
    
    logger.info("Syncing to database...")
    
    for category in data.get("categories", []):
        for item in category["items"]:
            # Update stock, price, name for existing items
            cursor.execute("""
                UPDATE products 
                SET stock = ?, price = ?, name = ?
                WHERE id = ?
            """, (item["stock"], item["price"], item["name"], item["id"]))
            
            if cursor.rowcount > 0:
                updated_count += 1
            else:
                # Optional: Insert if it's a new item (User might have added a new item too)
                cursor.execute("""
                    INSERT INTO products (id, name, price, category, stock, tags) 
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    item["id"], 
                    item["name"], 
                    item["price"], 
                    category["name"], 
                    item["stock"], 
                    json.dumps(item.get("tags", []))
                ))
                logger.info(f"Inserted new item: {item['name']}")
                updated_count += 1

    conn.commit()
    conn.close()
    logger.info(f"Sync complete. Updated/Verified {updated_count} items.")

if __name__ == "__main__":
    sync_catalog()
