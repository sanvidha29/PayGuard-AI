
import sqlite3

DATABASE_NAME = "payguard.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient TEXT NOT NULL,
            amount REAL NOT NULL,
            transaction_type TEXT DEFAULT 'UPI',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def save_transaction(recipient, amount, transaction_type="UPI"):
    conn = get_connection()

    cursor = conn.execute(
        """
        INSERT INTO transactions (recipient, amount, transaction_type)
        VALUES (?, ?, ?)
        """,
        (recipient.strip(), amount, transaction_type)
    )

    conn.commit()
    transaction_id = cursor.lastrowid
    conn.close()

    return transaction_id


def get_recent_duplicate(recipient, amount, minutes=10):
    conn = get_connection()

    cursor = conn.execute(
        """
        SELECT *
        FROM transactions
        WHERE LOWER(TRIM(recipient)) = LOWER(TRIM(?))
        AND ABS(amount - ?) < 0.01
        AND created_at >= datetime('now', ?)
        ORDER BY id DESC
        LIMIT 1
        """,
        (recipient, amount, f"-{minutes} minutes")
    )

    transaction = cursor.fetchone()
    conn.close()

    return dict(transaction) if transaction else None
