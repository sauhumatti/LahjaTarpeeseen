#!/usr/bin/env python3
"""Embed all gift-suitable products using Qwen3 embeddings."""

import os
import json
import requests
import sqlite3
import time
import struct
from datetime import datetime

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')
MODEL = "qwen/qwen3-embedding-8b"
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
BATCH_SIZE = 500
EMBEDDING_DIM = 4096


def init_db():
    """Create product_embeddings table if not exists."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS product_embeddings (
            product_id INTEGER PRIMARY KEY,
            embedding BLOB NOT NULL,
            model TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()
    print("Database initialized")


def get_products_to_embed() -> list[dict]:
    """Get in-stock products that haven't been embedded yet."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Skip category check - embed all in-stock products
    cur.execute('''
        SELECT p.id, p.name, p.brand, p.category
        FROM products p
        LEFT JOIN product_embeddings pe ON p.id = pe.product_id
        WHERE p.in_stock = 1
          AND pe.product_id IS NULL
        ORDER BY p.id
    ''')

    products = []
    for row in cur.fetchall():
        products.append({
            'id': row[0],
            'name': row[1] or '',
            'brand': row[2] or '',
            'category': row[3] or ''
        })

    conn.close()
    return products


def create_embedding_text(product: dict) -> str:
    """Create text to embed: Name + Brand + Category."""
    parts = [product['name']]
    if product['brand']:
        parts.append(f"Brand: {product['brand']}")
    if product['category']:
        parts.append(f"Category: {product['category']}")
    return " | ".join(parts)


def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Get embeddings for a batch of texts."""
    response = requests.post(
        "https://openrouter.ai/api/v1/embeddings",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "input": texts,
        },
        timeout=120,
    )

    if response.status_code == 429:
        raise Exception("Rate limited")

    if response.status_code != 200:
        raise Exception(f"API error: {response.status_code} - {response.text[:200]}")

    data = response.json()
    embeddings = sorted(data['data'], key=lambda x: x['index'])
    return [e['embedding'] for e in embeddings]


def embedding_to_blob(embedding: list[float]) -> bytes:
    """Convert embedding to float16 blob for storage."""
    import array
    # Convert to float16 for space savings
    float32_arr = array.array('f', embedding)
    # Pack as half-precision floats
    return struct.pack(f'{len(embedding)}e', *embedding)


def save_embeddings(product_ids: list[int], embeddings: list[list[float]]):
    """Save embeddings to database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    for pid, emb in zip(product_ids, embeddings):
        blob = embedding_to_blob(emb)
        cur.execute('''
            INSERT OR REPLACE INTO product_embeddings (product_id, embedding, model)
            VALUES (?, ?, ?)
        ''', (pid, blob, MODEL))

    conn.commit()
    conn.close()


def get_progress() -> tuple[int, int]:
    """Get current progress."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute('SELECT COUNT(*) FROM product_embeddings')
    embedded = cur.fetchone()[0]

    # Count all in-stock products
    cur.execute('SELECT COUNT(*) FROM products WHERE in_stock = 1')
    total = cur.fetchone()[0]

    conn.close()
    return embedded, total


def main():
    print("=" * 60)
    print("PRODUCT EMBEDDING")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    if not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY not set")
        return

    # Initialize database
    init_db()

    # Get products to embed
    products = get_products_to_embed()
    total_to_embed = len(products)

    embedded_count, total_target = get_progress()
    print(f"\nProgress: {embedded_count:,} / {total_target:,} already embedded")
    print(f"Remaining: {total_to_embed:,} products")

    if total_to_embed == 0:
        print("All products already embedded!")
        return

    total_batches = (total_to_embed + BATCH_SIZE - 1) // BATCH_SIZE
    print(f"Batches to process: {total_batches}")
    print("-" * 60)

    start_time = time.time()
    processed = 0
    errors = 0

    for i in range(0, total_to_embed, BATCH_SIZE):
        batch = products[i:i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1

        print(f"\nBatch {batch_num}/{total_batches} ({len(batch)} products)...", end=" ", flush=True)

        try:
            # Create texts
            texts = [create_embedding_text(p) for p in batch]

            # Get embeddings
            embeddings = get_embeddings(texts)

            # Save to database
            product_ids = [p['id'] for p in batch]
            save_embeddings(product_ids, embeddings)

            processed += len(batch)
            print(f"OK")

            # Progress update every 10 batches
            if batch_num % 10 == 0:
                elapsed = time.time() - start_time
                rate = processed / elapsed
                remaining = (total_to_embed - processed) / rate if rate > 0 else 0
                print(f"    Progress: {processed:,}/{total_to_embed:,} ({100*processed/total_to_embed:.1f}%)")
                print(f"    Rate: {rate:.1f} products/sec, ETA: {remaining/60:.1f} min")

        except Exception as e:
            print(f"ERROR: {e}")
            errors += 1

            if "Rate limited" in str(e):
                print("    Waiting 60s for rate limit...")
                time.sleep(60)
            elif "timeout" in str(e).lower():
                print("    Timeout - retrying in 10s...")
                time.sleep(10)
                # Retry this batch
                try:
                    texts = [create_embedding_text(p) for p in batch]
                    embeddings = get_embeddings(texts)
                    product_ids = [p['id'] for p in batch]
                    save_embeddings(product_ids, embeddings)
                    processed += len(batch)
                    print(f"    Retry OK")
                except Exception as retry_e:
                    print(f"    Retry failed: {retry_e}")
            else:
                time.sleep(5)

        # No delay - high rate limits

    # Summary
    elapsed = time.time() - start_time
    print("\n" + "=" * 60)
    print("COMPLETED")
    print("=" * 60)
    print(f"Processed: {processed:,} products")
    print(f"Errors: {errors}")
    print(f"Time: {elapsed/60:.1f} minutes")

    embedded_count, total_target = get_progress()
    print(f"Total embedded: {embedded_count:,} / {total_target:,}")
    print(f"\nFinished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
