#!/usr/bin/env python3
"""Test Qwen3 embeddings with 500 products."""

import os
import json
import requests
import sqlite3
import time
import numpy as np
from typing import List

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')
MODEL = "qwen/qwen3-embedding-8b"
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
BATCH_SIZE = 50  # Embed 50 products at a time


def get_sample_products(n: int) -> list[dict]:
    """Get n random in-stock products."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute('''
        SELECT id, name, category, brand, price
        FROM products
        WHERE in_stock = 1 AND name IS NOT NULL
        ORDER BY RANDOM()
        LIMIT ?
    ''', (n,))

    products = []
    for row in cur.fetchall():
        products.append({
            'id': row[0],
            'name': row[1] or '',
            'category': row[2] or '',
            'brand': row[3] or '',
            'price': row[4] or 0
        })

    conn.close()
    return products


def create_embedding_text(product: dict) -> str:
    """Create text to embed for a product."""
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
        timeout=60,
    )

    if response.status_code != 200:
        raise Exception(f"API error: {response.status_code} - {response.text}")

    data = response.json()
    # Sort by index to maintain order
    embeddings = sorted(data['data'], key=lambda x: x['index'])
    return [e['embedding'] for e in embeddings]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    a = np.array(a)
    b = np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


def search_products(query: str, product_embeddings: list[tuple], top_k: int = 10) -> list[tuple]:
    """Search products by query similarity."""
    # Get query embedding
    query_embedding = get_embeddings([query])[0]

    # Calculate similarities
    results = []
    for product, embedding in product_embeddings:
        similarity = cosine_similarity(query_embedding, embedding)
        results.append((product, similarity))

    # Sort by similarity
    results.sort(key=lambda x: -x[1])
    return results[:top_k]


def main():
    if not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY not set")
        return

    print("="*60)
    print("EMBEDDING TEST")
    print("="*60)

    # Get sample products
    print("\nFetching 500 random products...")
    products = get_sample_products(500)
    print(f"Got {len(products)} products")

    # Create texts for embedding
    texts = [create_embedding_text(p) for p in products]
    print(f"\nSample texts:")
    for t in texts[:3]:
        print(f"  - {t[:80]}...")

    # Embed in batches
    print(f"\nEmbedding {len(texts)} products in batches of {BATCH_SIZE}...")
    all_embeddings = []
    total_tokens = 0
    start_time = time.time()

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        print(f"  Batch {i//BATCH_SIZE + 1}/{(len(texts) + BATCH_SIZE - 1)//BATCH_SIZE}...", end=" ", flush=True)

        embeddings = get_embeddings(batch)
        all_embeddings.extend(embeddings)
        print(f"OK ({len(embeddings)} embeddings)")

        time.sleep(0.5)  # Rate limit

    elapsed = time.time() - start_time
    print(f"\nEmbedding completed in {elapsed:.1f}s")
    print(f"Embedding dimension: {len(all_embeddings[0])}")

    # Create product-embedding pairs
    product_embeddings = list(zip(products, all_embeddings))

    # Test searches
    print("\n" + "="*60)
    print("SEARCH TESTS")
    print("="*60)

    test_queries = [
        "umbrella",
        "sateenvarjo",
        "romantic gift for wife",
        "lahja miehelle",
        "kitchen gadgets",
        "candles",
        "perfume",
        "kids toys",
        "coffee",
        "jewelry necklace",
    ]

    for query in test_queries:
        print(f"\n🔍 Query: \"{query}\"")
        print("-" * 40)

        results = search_products(query, product_embeddings, top_k=5)

        for i, (product, score) in enumerate(results, 1):
            print(f"  {i}. [{score:.3f}] {product['name'][:50]}")
            print(f"      {product['price']}€ | {product['category'][:30]}")


if __name__ == "__main__":
    main()
