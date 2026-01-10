#!/usr/bin/env python3
"""Categorize all product categories using LLM."""

import os
import json
import requests
import time
import sqlite3
from datetime import datetime

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')
MODEL = "xiaomi/mimo-v2-flash:free"
BATCH_SIZE = 100
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')

GIFT_CATEGORIES = [
    "Beauty & Fragrances",
    "Home & Decor",
    "Jewelry & Accessories",
    "Toys & Games",
    "Books & Media",
    "Fashion & Clothing",
    "Electronics & Gadgets",
    "Sports & Outdoors",
    "Kids & Baby",
    "Pets",
    "Food & Drinks",
    "Not Suitable for Gifts",
    "Unknown",
]

PROMPT = """Classify product categories for a gift website. You MUST use ONLY these exact category names:

ALLOWED CATEGORIES (use these exact strings):
1. Beauty & Fragrances - cosmetics, perfumes, skincare, haircare, makeup
2. Home & Decor - furniture, candles, lighting, kitchenware, garden, decoration, vases, party supplies, home textiles
3. Jewelry & Accessories - jewelry, watches, bags, wallets, scarves
4. Toys & Games - toys, games, puzzles, hobby items, LEGO, board games, crafts, DIY kits
5. Books & Media - books, audiobooks, music, movies, art supplies, stationery
6. Fashion & Clothing - clothing, shoes, hats, swimwear, sportswear, costumes
7. Electronics & Gadgets - electronics, headphones, smart home, cameras, phones, phone cases
8. Sports & Outdoors - sports equipment, outdoor gear, fitness, camping
9. Kids & Baby - children's products, baby items
10. Pets - pet products, dog, cat, small animals
11. Food & Drinks - food, drinks, sweets, coffee, tea, alcohol, vitamins, supplements
12. Not Suitable for Gifts - cables, cartridges, replacement parts, services, industrial tools
13. Unknown - numeric codes, meaningless text

IMPORTANT: Only use the exact category names above. Do not invent new categories.

Categories to classify:
{categories}

Respond with ONLY valid JSON. Example:
{{"Parfyymit": "Beauty & Fragrances", "Kaapelit": "Not Suitable for Gifts", "188": "Unknown"}}"""


def init_db():
    """Create category_mappings table if not exists."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS category_mappings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_category TEXT UNIQUE NOT NULL,
            gift_category TEXT NOT NULL,
            product_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()
    print("Database initialized")


def get_unmapped_categories() -> list[tuple[str, int]]:
    """Get categories not yet mapped, with product counts."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute('''
        SELECT p.category, COUNT(*) as cnt
        FROM products p
        LEFT JOIN category_mappings cm ON p.category = cm.original_category
        WHERE p.category IS NOT NULL AND cm.id IS NULL
        GROUP BY p.category
        ORDER BY cnt DESC
    ''')

    results = cur.fetchall()
    conn.close()
    return results


def save_mappings(mappings: dict, category_counts: dict):
    """Save mappings to database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    for orig_cat, gift_cat in mappings.items():
        count = category_counts.get(orig_cat, 0)
        try:
            cur.execute('''
                INSERT OR REPLACE INTO category_mappings (original_category, gift_category, product_count)
                VALUES (?, ?, ?)
            ''', (orig_cat, gift_cat, count))
        except Exception as e:
            print(f"  Error saving {orig_cat}: {e}")

    conn.commit()
    conn.close()


def call_llm(categories: list[str]) -> dict:
    """Call LLM and return parsed mappings."""
    prompt = PROMPT.format(categories=json.dumps(categories, ensure_ascii=False, indent=2))

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
            },
            timeout=180,
        )

        if response.status_code == 429:
            return {"error": "rate_limit", "retry_after": 60}

        if response.status_code != 200:
            return {"error": response.text}

        data = response.json()
        content = data['choices'][0]['message']['content']

        # Parse JSON from response
        start = content.find('{')
        end = content.rfind('}') + 1
        if start >= 0 and end > start:
            json_str = content[start:end]
            result = json.loads(json_str)
            return {"mappings": result}
        else:
            return {"error": "No JSON found", "raw": content[:500]}

    except json.JSONDecodeError as e:
        return {"error": f"JSON parse error: {e}"}
    except Exception as e:
        return {"error": str(e)}


def main():
    print("="*60)
    print("CATEGORY CLASSIFICATION")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)

    if not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY not set")
        return

    # Initialize database
    init_db()

    # Get unmapped categories
    unmapped = get_unmapped_categories()
    total_categories = len(unmapped)
    print(f"\nUnmapped categories: {total_categories}")

    if total_categories == 0:
        print("All categories already mapped!")
        return

    # Create lookup for counts
    category_counts = {cat: count for cat, count in unmapped}
    categories = [cat for cat, _ in unmapped]

    # Process in batches
    total_batches = (total_categories + BATCH_SIZE - 1) // BATCH_SIZE
    total_mapped = 0
    total_errors = 0
    start_time = time.time()

    print(f"Batches to process: {total_batches} (batch size: {BATCH_SIZE})")
    print("-"*60)

    for i in range(0, total_categories, BATCH_SIZE):
        batch_num = i // BATCH_SIZE + 1
        batch = categories[i:i + BATCH_SIZE]

        print(f"\nBatch {batch_num}/{total_batches} ({len(batch)} categories)...", end=" ", flush=True)

        result = call_llm(batch)

        if "error" in result:
            if result["error"] == "rate_limit":
                print(f"RATE LIMITED - waiting 60s")
                time.sleep(60)
                # Retry
                result = call_llm(batch)

            if "error" in result:
                print(f"ERROR: {result['error'][:50]}")
                total_errors += len(batch)
                continue

        mappings = result.get("mappings", {})

        # Validate and save
        valid_mappings = {}
        for orig, gift in mappings.items():
            if gift in GIFT_CATEGORIES:
                valid_mappings[orig] = gift
            else:
                valid_mappings[orig] = "Unknown"
                print(f"\n  Invalid category '{gift}' for '{orig[:30]}' -> Unknown")

        save_mappings(valid_mappings, category_counts)
        total_mapped += len(valid_mappings)

        print(f"OK ({len(valid_mappings)} mapped)")

        # Rate limit: max 20 requests per minute
        time.sleep(3)

    # Summary
    elapsed = time.time() - start_time
    print("\n" + "="*60)
    print("COMPLETED")
    print("="*60)
    print(f"Total categories: {total_categories}")
    print(f"Successfully mapped: {total_mapped}")
    print(f"Errors: {total_errors}")
    print(f"Time: {elapsed:.1f}s ({elapsed/60:.1f} minutes)")

    # Show distribution
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        SELECT gift_category, COUNT(*) as cat_count, SUM(product_count) as prod_count
        FROM category_mappings
        GROUP BY gift_category
        ORDER BY prod_count DESC
    ''')

    print("\n" + "="*60)
    print("GIFT CATEGORY DISTRIBUTION")
    print("="*60)
    print(f"{'Gift Category':<30} {'Categories':>10} {'Products':>12}")
    print("-"*60)

    for row in cur.fetchall():
        print(f"{row[0]:<30} {row[1]:>10} {row[2]:>12,}")

    conn.close()
    print(f"\nFinished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
