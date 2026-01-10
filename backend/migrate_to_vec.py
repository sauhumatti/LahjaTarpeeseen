#!/usr/bin/env python3
"""Migrate embeddings from BLOB storage to sqlite-vec virtual table."""

import sqlite3
import sqlite_vec
import struct
import time
from datetime import datetime

DB_PATH = 'data/products.db'
EMBEDDING_DIM = 4096
BATCH_SIZE = 1000


def blob_to_floats(blob: bytes) -> list[float]:
    """Convert float16 blob to list of floats."""
    return list(struct.unpack(f'{EMBEDDING_DIM}e', blob))


def main():
    print("=" * 60)
    print("MIGRATE EMBEDDINGS TO SQLITE-VEC")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Connect and load extension
    conn = sqlite3.connect(DB_PATH)
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    cur = conn.cursor()

    # Drop and recreate vec table
    print("\nDropping existing product_vectors table if exists...")
    cur.execute("DROP TABLE IF EXISTS product_vectors")

    print("Creating product_vectors table...")
    cur.execute(f'''
        CREATE VIRTUAL TABLE product_vectors USING vec0(
            product_id INTEGER PRIMARY KEY,
            embedding FLOAT[{EMBEDDING_DIM}]
        )
    ''')
    conn.commit()
    print("Table created.")

    # Count existing embeddings
    cur.execute("SELECT COUNT(*) FROM product_embeddings")
    total = cur.fetchone()[0]
    print(f"\nEmbeddings to migrate: {total:,}")

    if total == 0:
        print("No embeddings to migrate.")
        return

    # Load all embeddings into memory first
    print("Loading embeddings from database...")
    cur.execute("SELECT product_id, embedding FROM product_embeddings")
    all_rows = cur.fetchall()
    print(f"Loaded {len(all_rows):,} rows")

    # Migrate in batches
    print(f"\nMigrating in batches of {BATCH_SIZE}...")
    start_time = time.time()
    migrated = 0

    batch = []
    for row in all_rows:
        product_id = row[0]
        embedding = blob_to_floats(row[1])
        batch.append((product_id, sqlite_vec.serialize_float32(embedding)))

        if len(batch) >= BATCH_SIZE:
            # Insert batch
            cur.executemany(
                "INSERT INTO product_vectors (product_id, embedding) VALUES (?, ?)",
                batch
            )
            conn.commit()
            migrated += len(batch)

            elapsed = time.time() - start_time
            rate = migrated / elapsed if elapsed > 0 else 0
            eta = (total - migrated) / rate if rate > 0 else 0
            print(f"  Migrated: {migrated:,} / {total:,} ({100*migrated/total:.1f}%) - {rate:.0f}/sec - ETA: {eta:.0f}s")

            batch = []

    # Insert remaining
    if batch:
        cur.executemany(
            "INSERT INTO product_vectors (product_id, embedding) VALUES (?, ?)",
            batch
        )
        conn.commit()
        migrated += len(batch)

    elapsed = time.time() - start_time
    print(f"\n{'=' * 60}")
    print("MIGRATION COMPLETE")
    print("=" * 60)
    print(f"Migrated: {migrated:,} embeddings")
    print(f"Time: {elapsed:.1f} seconds")

    # Verify
    cur.execute("SELECT COUNT(*) FROM product_vectors")
    count = cur.fetchone()[0]
    print(f"Verified: {count:,} vectors in product_vectors")

    conn.close()
    print(f"\nFinished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
