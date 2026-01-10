#!/usr/bin/env python3
"""
Automatically map product categories to gift categories using LLM.
"""

import sqlite3
import os
import json
import time
import requests

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')
DB_PATH = 'data/products.db'

GIFT_CATEGORIES = [
    "Home & Decor",
    "Beauty & Fragrances",
    "Electronics & Gadgets",
    "Sports & Outdoors",
    "Jewelry & Accessories",
    "Fashion & Clothing",
    "Toys & Games",
    "Food & Drinks",
    "Books & Media",
    "Kids & Baby",
    "Pets",
    "Not Suitable for Gifts"
]

def get_unmapped_categories(conn):
    """Get all unmapped categories with their product counts."""
    cur = conn.cursor()
    cur.execute('''
        SELECT p.category, COUNT(*) as cnt
        FROM products p
        LEFT JOIN category_mappings cm ON p.category = cm.original_category
        WHERE p.in_stock = 1 AND cm.original_category IS NULL
              AND p.category IS NOT NULL AND p.category != ''
        GROUP BY p.category
        ORDER BY cnt DESC
    ''')
    return cur.fetchall()

def map_categories_batch(categories: list[tuple[str, int]]) -> dict:
    """Use LLM to map a batch of categories."""

    # Build the prompt
    cat_list = "\n".join([f"- {cat}" for cat, _ in categories])

    prompt = f"""Map each product category to ONE of these gift categories:
{json.dumps(GIFT_CATEGORIES, indent=2)}

Categories to map:
{cat_list}

Rules:
- "Not Suitable for Gifts" = cables, adapters, spare parts, industrial items, consumables (ink cartridges, toner), generic services
- Fashion items (shoes, clothing) = "Fashion & Clothing"
- Children's items = "Kids & Baby"
- Pet products = "Pets"
- Furniture, home textiles, decor = "Home & Decor"
- Sports equipment, outdoor gear = "Sports & Outdoors"
- Tech, gadgets, phones, computers = "Electronics & Gadgets"
- Cosmetics, perfume, skincare = "Beauty & Fragrances"
- Watches, jewelry, bags, accessories = "Jewelry & Accessories"
- Books, music, movies, games = "Books & Media" or "Toys & Games"
- Food, drinks, gourmet = "Food & Drinks"

Return ONLY a JSON object mapping each category to its gift category. Example:
{{"Category Name": "Gift Category", "Another Category": "Fashion & Clothing"}}"""

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "google/gemini-2.0-flash-001",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1
        },
        timeout=120
    )

    if response.status_code != 200:
        raise Exception(f"API error: {response.status_code} - {response.text}")

    content = response.json()['choices'][0]['message']['content']

    # Extract JSON from response
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0]
    elif "```" in content:
        content = content.split("```")[1].split("```")[0]

    return json.loads(content.strip())

def save_mappings(conn, mappings: dict, category_counts: dict):
    """Save mappings to database."""
    cur = conn.cursor()
    for original, gift in mappings.items():
        if gift not in GIFT_CATEGORIES:
            gift = "Unknown"
        count = category_counts.get(original, 0)
        cur.execute('''
            INSERT OR REPLACE INTO category_mappings (original_category, gift_category, product_count)
            VALUES (?, ?, ?)
        ''', (original, gift, count))
    conn.commit()

def main():
    print("=" * 60)
    print("CATEGORY MAPPING")
    print(f"Started: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    conn = sqlite3.connect(DB_PATH)

    # Get unmapped categories
    unmapped = get_unmapped_categories(conn)
    print(f"\nUnmapped categories: {len(unmapped):,}")
    print(f"Products affected: {sum(c[1] for c in unmapped):,}")

    if not unmapped:
        print("All categories are mapped!")
        return

    # Process in batches
    BATCH_SIZE = 50
    total_mapped = 0
    errors = 0

    category_counts = {cat: cnt for cat, cnt in unmapped}

    for i in range(0, len(unmapped), BATCH_SIZE):
        batch = unmapped[i:i+BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        total_batches = (len(unmapped) + BATCH_SIZE - 1) // BATCH_SIZE

        print(f"\nBatch {batch_num}/{total_batches} ({len(batch)} categories)...", end=" ", flush=True)

        try:
            mappings = map_categories_batch(batch)
            save_mappings(conn, mappings, category_counts)
            total_mapped += len(mappings)
            print(f"OK ({len(mappings)} mapped)")

            if batch_num % 10 == 0:
                products_mapped = sum(category_counts.get(cat, 0) for cat in list(mappings.keys())[:len(batch)])
                print(f"    Progress: {total_mapped:,}/{len(unmapped):,} categories")

        except Exception as e:
            errors += 1
            print(f"ERROR: {e}")
            # Continue with next batch

        # Small delay to avoid rate limits
        time.sleep(0.5)

    print("\n" + "=" * 60)
    print("COMPLETED")
    print("=" * 60)
    print(f"Mapped: {total_mapped:,} categories")
    print(f"Errors: {errors}")
    print(f"Finished: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    conn.close()

if __name__ == "__main__":
    main()
