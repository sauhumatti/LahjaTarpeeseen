#!/usr/bin/env python3
"""Migrate embeddings from sqlite-vec to ChromaDB for faster vector search."""

import os
import sqlite3
import struct
import numpy as np
import chromadb
from chromadb.config import Settings

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
CHROMA_PATH = os.path.join(os.path.dirname(__file__), 'data', 'chromadb')
EMBEDDING_DIM = 4096
BATCH_SIZE = 500  # Smaller batches to save memory


def blob_to_floats(blob: bytes) -> list[float]:
    """Convert stored float16 blob back to float32 list."""
    arr = np.frombuffer(blob, dtype=np.float16)
    return arr.astype(np.float32).tolist()


def main():
    print("Setting up ChromaDB...")

    # Create ChromaDB client with persistent storage
    client = chromadb.PersistentClient(
        path=CHROMA_PATH,
        settings=Settings(anonymized_telemetry=False)
    )

    # Create or get collection
    collection = client.get_or_create_collection(
        name="products",
        metadata={"hnsw:space": "cosine"}  # Use cosine similarity
    )

    existing_count = collection.count()
    print(f"Existing vectors in ChromaDB: {existing_count}")

    # Connect to SQLite
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Get total embeddings count
    cur.execute("SELECT COUNT(*) FROM product_embeddings")
    total = cur.fetchone()[0]
    print(f"Total embeddings in SQLite: {total}")

    if existing_count >= total:
        print("Migration already complete!")
        return

    # Get max product_id already migrated (more memory efficient than loading all IDs)
    start_from_id = 0
    if existing_count > 0:
        # Get the highest ID in ChromaDB by sampling
        sample = collection.get(limit=1, offset=existing_count - 1)
        if sample['ids']:
            start_from_id = int(sample['ids'][0])
        print(f"Resuming from product_id > {start_from_id}")

    # Fetch embeddings in batches using product_id ordering
    print("Fetching embeddings from SQLite...")
    cur.execute("""
        SELECT pe.product_id, pe.embedding, p.name, p.brand, p.category, p.price
        FROM product_embeddings pe
        JOIN products p ON p.id = pe.product_id
        JOIN category_mappings cm ON p.category = cm.original_category
        WHERE cm.gift_category NOT IN ('Not Suitable for Gifts', 'Unknown')
          AND pe.product_id > ?
        ORDER BY pe.product_id
    """, (start_from_id,))

    batch_ids = []
    batch_embeddings = []
    batch_metadatas = []
    migrated = 0

    for row in cur:
        product_id, embedding_blob, name, brand, category, price = row
        str_id = str(product_id)

        # Convert embedding
        embedding = blob_to_floats(embedding_blob)

        batch_ids.append(str_id)
        batch_embeddings.append(embedding)
        batch_metadatas.append({
            "name": name or "",
            "brand": brand or "",
            "category": category or "",
            "price": float(price) if price else 0.0
        })

        if len(batch_ids) >= BATCH_SIZE:
            collection.add(
                ids=batch_ids,
                embeddings=batch_embeddings,
                metadatas=batch_metadatas
            )
            migrated += len(batch_ids)
            print(f"Migrated {existing_count + migrated} / {total} ({100*(existing_count + migrated)/total:.1f}%)", flush=True)

            batch_ids = []
            batch_embeddings = []
            batch_metadatas = []

            # Force garbage collection to free memory
            import gc
            gc.collect()

    # Final batch
    if batch_ids:
        collection.add(
            ids=batch_ids,
            embeddings=batch_embeddings,
            metadatas=batch_metadatas
        )
        migrated += len(batch_ids)
        print(f"Migrated {migrated} / {total} ({100*migrated/total:.1f}%)")

    conn.close()

    final_count = collection.count()
    print(f"\nMigration complete! ChromaDB now has {final_count} vectors")

    # Test search speed
    print("\nTesting search speed...")
    import time

    # Get a sample embedding for testing
    sample = collection.get(limit=1, include=["embeddings"])
    if sample['embeddings']:
        test_embedding = sample['embeddings'][0]

        start = time.time()
        results = collection.query(
            query_embeddings=[test_embedding],
            n_results=20
        )
        search_time = time.time() - start
        print(f"Search time: {search_time*1000:.0f}ms (vs ~4000ms with sqlite-vec)")


if __name__ == "__main__":
    main()
