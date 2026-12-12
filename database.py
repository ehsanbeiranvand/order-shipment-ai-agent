
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "agent.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    with get_connection() as conn:

        # Orders
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY,
                customer TEXT NOT NULL,
                status TEXT NOT NULL,
                tracking_code TEXT
            )
        """)

        # Shipments
        conn.execute("""
            CREATE TABLE IF NOT EXISTS shipments (
                tracking_code TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                location TEXT NOT NULL,
                estimated_delivery TEXT
            )
        """)

        # Conversations
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Persistent message history
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                message_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(conversation_id)
            )
        """)

        # Initial sample data
        conn.execute("""
            INSERT OR IGNORE INTO orders
            VALUES (1234, 'Ali', 'shipped', 'TRK-9081')
        """)

        conn.execute("""
            INSERT OR IGNORE INTO orders
            VALUES (1235, 'Reza', 'processing', NULL)
        """)

        conn.execute("""
            INSERT OR IGNORE INTO shipments
            VALUES (
                'TRK-9081',
                'in_transit',
                'Distribution Center',
                '2026-12-12'
            )
        """)


if __name__ == "__main__":
    initialize_database()
    print(f"Database initialized: {DB_PATH}")
