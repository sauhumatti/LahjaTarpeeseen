"""
SQLite database connection and schema management for local product storage.
"""
import sqlite3
import os
from contextlib import contextmanager
from typing import Generator, Optional
from pathlib import Path

# Database path - configurable via environment variable
DB_PATH = os.getenv("SQLITE_DB_PATH", str(Path(__file__).parent.parent / "data" / "products.db"))

# Ensure data directory exists
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    """Get a new database connection with row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Context manager for database connections."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_database():
    """Initialize the database with required tables."""
    with get_db() as conn:
        cursor = conn.cursor()

        # Programs table: Adtraction affiliate programs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS programs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                program_id TEXT UNIQUE NOT NULL,
                program_name TEXT NOT NULL,
                program_url TEXT,
                feed_url TEXT,
                market TEXT DEFAULT 'FI',
                currency TEXT DEFAULT 'EUR',
                commission_rate TEXT,
                commission_type TEXT,
                category_name TEXT,
                logo_url TEXT,
                last_sync_at TIMESTAMP,
                products_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Products table: Full catalog from feeds
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                program_id TEXT NOT NULL,
                sku TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                price REAL,
                original_price REAL,
                currency TEXT DEFAULT 'EUR',
                category TEXT,
                brand TEXT,
                image_url TEXT,
                product_url TEXT,
                tracking_url TEXT NOT NULL,
                in_stock INTEGER DEFAULT 1,
                ean TEXT,
                extra_images TEXT,
                extra_data TEXT,
                feed_updated_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(program_id, sku),
                FOREIGN KEY (program_id) REFERENCES programs(program_id)
            )
        """)

        # Create indexes for common queries
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_program ON products(program_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_name ON products(name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_category ON products(category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_brand ON products(brand)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_price ON products(price)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_in_stock ON products(in_stock)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_updated ON products(updated_at)")

        # Full-text search index
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS products_fts USING fts5(
                name,
                description,
                category,
                brand,
                content='products',
                content_rowid='id'
            )
        """)

        # Triggers to keep FTS index in sync
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS products_ai AFTER INSERT ON products BEGIN
                INSERT INTO products_fts(rowid, name, description, category, brand)
                VALUES (new.id, new.name, new.description, new.category, new.brand);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS products_ad AFTER DELETE ON products BEGIN
                INSERT INTO products_fts(products_fts, rowid, name, description, category, brand)
                VALUES ('delete', old.id, old.name, old.description, old.category, old.brand);
            END
        """)

        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS products_au AFTER UPDATE ON products BEGIN
                INSERT INTO products_fts(products_fts, rowid, name, description, category, brand)
                VALUES ('delete', old.id, old.name, old.description, old.category, old.brand);
                INSERT INTO products_fts(rowid, name, description, category, brand)
                VALUES (new.id, new.name, new.description, new.category, new.brand);
            END
        """)

        # Sync logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sync_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                program_id TEXT NOT NULL,
                sync_type TEXT DEFAULT 'full',
                status TEXT NOT NULL,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                products_added INTEGER DEFAULT 0,
                products_updated INTEGER DEFAULT 0,
                products_removed INTEGER DEFAULT 0,
                error_message TEXT,
                FOREIGN KEY (program_id) REFERENCES programs(program_id)
            )
        """)

        # Curated products tracking (what has been pushed to Supabase)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS curated_products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                local_product_id INTEGER NOT NULL UNIQUE,
                supabase_product_id INTEGER,
                curator_notes TEXT,
                curated_by TEXT,
                curated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_synced_at TIMESTAMP,
                FOREIGN KEY (local_product_id) REFERENCES products(id)
            )
        """)

        # Admin users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                display_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login_at TIMESTAMP
            )
        """)

        conn.commit()
        print(f"Database initialized at {DB_PATH}")


def row_to_dict(row: Optional[sqlite3.Row]) -> Optional[dict]:
    """Convert a sqlite3.Row to a dictionary."""
    if row is None:
        return None
    return dict(row)


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict]:
    """Convert a list of sqlite3.Row to list of dictionaries."""
    return [dict(row) for row in rows]


# Initialize database on module import
if __name__ == "__main__":
    init_database()
