#!/usr/bin/env python3
"""Test LLM with batch size of 100 categories, English gift categories."""

import os
import json
import requests
import time
import sqlite3

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')

MODEL = "xiaomi/mimo-v2-flash:free"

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

PROMPT = """You are a product categorizer for a gift recommendation website.

Classify each product category into ONE of these gift categories:
- Beauty & Fragrances (cosmetics, perfumes, skincare, haircare, makeup)
- Home & Decor (furniture, candles, lighting, kitchenware, garden, decoration)
- Jewelry & Accessories (jewelry, watches, bags, wallets, scarves)
- Toys & Games (toys, games, puzzles, hobby items, LEGO, board games)
- Books & Media (books, audiobooks, music, movies, art supplies, stationery)
- Fashion & Clothing (clothing, shoes, hats, swimwear, sportswear)
- Electronics & Gadgets (electronics, headphones, smart home, cameras, phones)
- Sports & Outdoors (sports equipment, outdoor gear, fitness, camping)
- Kids & Baby (children's products, baby items, kids costumes)
- Pets (pet products, dog, cat, small animals)
- Food & Drinks (food, drinks, sweets, coffee, tea, alcohol)
- Not Suitable for Gifts (cables, cartridges, replacement parts, services, industrial tools, spare parts)
- Unknown (unclear, numeric codes only, meaningless text like "simple" or "configurable")

Categories to classify:
{categories}

Respond with ONLY a valid JSON object mapping each input category to exactly one gift category.
Example: {{"Parfyymit Tuoksut": "Beauty & Fragrances", "Verkkokaapelit": "Not Suitable for Gifts", "188": "Unknown"}}"""


def get_categories(n: int) -> list[str]:
    """Get n categories ordered by product count."""
    conn = sqlite3.connect('data/products.db')
    cur = conn.cursor()

    cur.execute('''
        SELECT category FROM products
        WHERE category IS NOT NULL
        GROUP BY category
        ORDER BY COUNT(*) DESC
        LIMIT ?
    ''', (n,))

    categories = [row[0] for row in cur.fetchall()]
    conn.close()
    return categories


def call_llm(categories: list[str]) -> dict:
    """Call LLM and return parsed mappings."""
    prompt = PROMPT.format(categories=json.dumps(categories, ensure_ascii=False, indent=2))

    start_time = time.time()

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

        elapsed = time.time() - start_time

        if response.status_code != 200:
            return {"error": response.text, "time": elapsed}

        data = response.json()
        content = data['choices'][0]['message']['content']

        # Parse JSON from response
        start = content.find('{')
        end = content.rfind('}') + 1
        if start >= 0 and end > start:
            json_str = content[start:end]
            result = json.loads(json_str)
            return {"mappings": result, "time": elapsed, "raw": content}
        else:
            return {"error": "No JSON found", "time": elapsed, "raw": content}

    except json.JSONDecodeError as e:
        return {"error": f"JSON parse error: {e}", "time": time.time() - start_time, "raw": content}
    except Exception as e:
        return {"error": str(e), "time": time.time() - start_time}


def main():
    if not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY not set")
        return

    print(f"Model: {MODEL}")
    print(f"Testing batch size: 100")
    print("="*60)

    # Get 100 categories
    categories = get_categories(100)
    print(f"Fetched {len(categories)} categories")
    print(f"\nFirst 10: {categories[:10]}")
    print(f"Last 10: {categories[-10:]}")

    print(f"\nCalling LLM...", flush=True)
    result = call_llm(categories)

    if "error" in result and "mappings" not in result:
        print(f"ERROR: {result['error']}")
        if "raw" in result:
            print(f"\nRaw response:\n{result['raw'][:2000]}")
        return

    mappings = result.get("mappings", {})
    elapsed = result.get("time", 0)

    print(f"Time: {elapsed:.1f}s")
    print(f"Mapped: {len(mappings)}/{len(categories)}")

    # Validate categories
    valid = sum(1 for v in mappings.values() if v in GIFT_CATEGORIES)
    invalid = [v for v in mappings.values() if v not in GIFT_CATEGORIES]
    print(f"Valid gift categories: {valid}/{len(mappings)}")

    if invalid:
        print(f"Invalid categories found: {set(invalid)}")

    # Distribution
    print(f"\n{'='*60}")
    print("CATEGORY DISTRIBUTION")
    print('='*60)

    dist = {}
    for v in mappings.values():
        dist[v] = dist.get(v, 0) + 1

    for cat, count in sorted(dist.items(), key=lambda x: -x[1]):
        bar = "█" * count
        print(f"  {cat:25} {count:3} {bar}")

    # Show some mappings
    print(f"\n{'='*60}")
    print("SAMPLE MAPPINGS (by gift category)")
    print('='*60)

    by_gift_cat = {}
    for orig, gift in mappings.items():
        if gift not in by_gift_cat:
            by_gift_cat[gift] = []
        by_gift_cat[gift].append(orig)

    for gift_cat in GIFT_CATEGORIES:
        if gift_cat in by_gift_cat:
            samples = by_gift_cat[gift_cat][:3]
            print(f"\n{gift_cat}:")
            for s in samples:
                print(f"  - {s[:60]}")


if __name__ == "__main__":
    main()
