#!/usr/bin/env python3
"""Embed products using parallel workers for maximum speed."""

import sys
sys.stdout.reconfigure(line_buffering=True)

import os
import json
import requests
import sqlite3
import time
import struct
import concurrent.futures
from datetime import datetime
from threading import Lock

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')
MODEL = "qwen/qwen3-embedding-8b"
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
BATCH_SIZE = 500
NUM_WORKERS = 3  # 3 parallel workers
EMBEDDING_DIM = 4096

db_lock = Lock()
progress_lock = Lock()
processed_count = 0
error_count = 0


def init_db():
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


def get_products_to_embed() -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        SELECT p.id, p.name, p.brand, p.category
        FROM products p
        LEFT JOIN product_embeddings pe ON p.id = pe.product_id
        WHERE p.in_stock = 1 AND pe.product_id IS NULL
        ORDER BY p.id
    ''')
    products = [{'id': r[0], 'name': r[1] or '', 'brand': r[2] or '', 'category': r[3] or ''}
                for r in cur.fetchall()]
    conn.close()
    return products


def create_embedding_text(product: dict) -> str:
    parts = [product['name']]
    if product['brand']:
        parts.append(f"Brand: {product['brand']}")
    if product['category']:
        parts.append(f"Category: {product['category']}")
    return " | ".join(parts)


def get_embeddings(texts: list[str]) -> list[list[float]]:
    response = requests.post(
        "https://openrouter.ai/api/v1/embeddings",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={"model": MODEL, "input": texts},
        timeout=180,
    )
    if response.status_code == 429:
        raise Exception("Rate limited")
    if response.status_code != 200:
        raise Exception(f"API error: {response.status_code}")
    data = response.json()
    embeddings = sorted(data['data'], key=lambda x: x['index'])
    return [e['embedding'] for e in embeddings]


def embedding_to_blob(embedding: list[float]) -> bytes:
    return struct.pack(f'{len(embedding)}e', *embedding)


def save_embeddings(product_ids: list[int], embeddings: list[list[float]]):
    with db_lock:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        for pid, emb in zip(product_ids, embeddings):
            blob = embedding_to_blob(emb)
            cur.execute('INSERT OR REPLACE INTO product_embeddings (product_id, embedding, model) VALUES (?, ?, ?)',
                        (pid, blob, MODEL))
        conn.commit()
        conn.close()


def process_batch(batch: list[dict], batch_num: int, total_batches: int) -> int:
    global processed_count, error_count
    try:
        texts = [create_embedding_text(p) for p in batch]
        embeddings = get_embeddings(texts)
        product_ids = [p['id'] for p in batch]
        save_embeddings(product_ids, embeddings)

        with progress_lock:
            processed_count += len(batch)
        return len(batch)
    except Exception as e:
        with progress_lock:
            error_count += 1
        print(f"Batch {batch_num} ERROR: {e}")
        if "Rate limited" in str(e):
            time.sleep(30)
        return 0


def main():
    global processed_count, error_count

    print("=" * 60)
    print("PARALLEL PRODUCT EMBEDDING")
    print(f"Workers: {NUM_WORKERS}")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    init_db()
    products = get_products_to_embed()
    total = len(products)

    print(f"\nRemaining: {total:,} products")
    if total == 0:
        print("All done!")
        return

    batches = [products[i:i+BATCH_SIZE] for i in range(0, total, BATCH_SIZE)]
    total_batches = len(batches)
    print(f"Batches: {total_batches} ({BATCH_SIZE} each)")
    print("-" * 60)

    start_time = time.time()

    with concurrent.futures.ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = []
        for i, batch in enumerate(batches):
            future = executor.submit(process_batch, batch, i+1, total_batches)
            futures.append((i+1, future))

        completed = 0
        for batch_num, future in futures:
            result = future.result()
            completed += 1

            if completed % 10 == 0:
                elapsed = time.time() - start_time
                rate = processed_count / elapsed if elapsed > 0 else 0
                remaining = (total - processed_count) / rate / 60 if rate > 0 else 0
                print(f"Progress: {processed_count:,}/{total:,} ({100*processed_count/total:.1f}%) | "
                      f"Rate: {rate:.1f}/sec | ETA: {remaining:.1f} min | Errors: {error_count}")

    elapsed = time.time() - start_time
    print("\n" + "=" * 60)
    print("COMPLETED")
    print("=" * 60)
    print(f"Processed: {processed_count:,}")
    print(f"Errors: {error_count}")
    print(f"Time: {elapsed/60:.1f} min")
    print(f"Rate: {processed_count/elapsed:.1f}/sec")


if __name__ == "__main__":
    main()
