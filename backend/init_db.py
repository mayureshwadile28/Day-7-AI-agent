from src.database import Database
import logging

# Configure logging to see output
logging.basicConfig(level=logging.INFO)

print("Initializing database...")
db = Database("grocery.db")
print("Database initialized and migrated successfully.")
