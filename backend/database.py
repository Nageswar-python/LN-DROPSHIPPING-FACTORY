import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "factory.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT,
                supplier_name TEXT,
                supplier_cost REAL,
                selling_price REAL,
                status TEXT DEFAULT 'research'
            )
        """)

if __name__ == "__main__":
    initialize_database()
    print(f"Database ready: {DB_PATH}")
