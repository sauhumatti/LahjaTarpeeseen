#!/usr/bin/env python3
"""Migrate embeddings from SQLite to Qdrant for efficient vector search."""

import sys
sys.stdout.reconfigure(line_buffering=True)

import os
import sqlite3
import numpy as np
import requests
import time
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "products"
EMBEDDING_DIM = 4096
BATCH_SIZE = 100


def blob_to_floats(blob: bytes) -> list[float]:
    """Convert stored float16 blob back to float32 list."""
    arr = np.frombuffer(blob, dtype=np.float16)
    return arr.astype(np.float32).tolist()


def create_collection():
    """Create Qdrant collection if it doesn't exist."""
    resp = requests.get(f"{QDRANT_URL}/collections/{COLLECTION_NAME}")
    if resp.status_code == 200:
        count = resp.json()['result']['points_count']
        print(f"Collection '{COLLECTION_NAME}' exists with {count:,} points")
        return count

    config = {
        "vectors": {
            "size": EMBEDDING_DIM,
            "distance": "Cosine",
            "on_disk": True
        },
        "optimizers_config": {
            "memmap_threshold": 10000,
            "indexing_threshold": 20000
        },
        "hnsw_config": {
            "on_disk": True
        }
    }

    resp = requests.put(f"{QDRANT_URL}/collections/{COLLECTION_NAME}", json=config)
    if resp.status_code not in (200, 201):
        raise Exception(f"Failed to create collection: {resp.text}")

    print(f"Created collection '{COLLECTION_NAME}'")
    return 0


def upsert_batch(points: list):
    """Upsert a batch of points to Qdrant."""
    resp = requests.put(
        f"{QDRANT_URL}/collections/{COLLECTION_NAME}/points?wait=true",
        json={"points": points}
    )
    if resp.status_code != 200:
        raise Exception(f"Upsert failed: {resp.text}")


def main():
    print("=" * 60)
    print("QDRANT MIGRATION")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    existing_count = create_collection()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Count total
    cur.execute("SELECT COUNT(*) FROM product_embeddings")
    total = cur.fetchone()[0]
    print(f"Total embeddings: {total:,}")

    if existing_count >= total:
        print("Migration already complete!")
        return

    # Process in batches using keyset pagination on product_embeddings only
    print("Migrating in batches...")
    last_id = 0
    migrated = 0
    start_time = time.time()

    while True:
        # Fetch batch of embeddings
        cur.execute("""
            SELECT product_id, embedding
            FROM product_embeddings
            WHERE product_id > ?
            ORDER BY product_id
            LIMIT ?
        """, (last_id, BATCH_SIZE))

        rows = cur.fetchall()
        if not rows:
            break

        last_id = rows[-1][0]
        product_ids = [r[0] for r in rows]

        # Fetch product info for all IDs in batch
        placeholders = ','.join('?' * len(product_ids))
        cur.execute(f"""
            SELECT id, name, brand, category, price, image_url
            FROM products
            WHERE id IN ({placeholders}) AND in_stock = 1
        """, product_ids)

        products = {r[0]: r for r in cur.fetchall()}

        # Build points
        points = []
        for row in rows:
            pid = row[0]
            if pid not in products:
                continue  # Skip out-of-stock

            prod = products[pid]
            embedding = blob_to_floats(row[1])

            points.append({
                "id": pid,
                "vector": embedding,
                "payload": {
                    "name": prod[1] or "",
                    "brand": prod[2] or "",
                    "category": prod[3] or "",
                    "price": float(prod[4]) if prod[4] else 0.0,
                    "image_url": prod[5] or ""
                }
            })

        if points:
            upsert_batch(points)
            migrated += len(points)

            elapsed = time.time() - start_time
            rate = migrated / elapsed if elapsed > 0 else 0
            remaining = (total - migrated) / rate / 60 if rate > 0 else 0

            print(f"Progress: {migrated:,}/{total:,} ({100*migrated/total:.1f}%) | "
                  f"Rate: {rate:.0f}/sec | ETA: {remaining:.1f} min")

    conn.close()

    elapsed = time.time() - start_time
    print("\n" + "=" * 60)
    print("COMPLETED")
    print("=" * 60)
    print(f"Migrated: {migrated:,}")
    print(f"Time: {elapsed/60:.1f} min")
    if elapsed > 0:
        print(f"Rate: {migrated/elapsed:.0f}/sec")

    resp = requests.get(f"{QDRANT_URL}/collections/{COLLECTION_NAME}")
    final_count = resp.json()['result']['points_count']
    print(f"Final Qdrant count: {final_count:,}")


if __name__ == "__main__":
    main()
