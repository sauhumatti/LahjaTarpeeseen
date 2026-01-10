#!/usr/bin/env python3
"""Test LLM models with actual products for gift categorization."""

import os
import json
import requests
import time
import sqlite3

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')

MODELS = [
    "nvidia/nemotron-3-nano-30b-a3b:free",
    "xiaomi/mimo-v2-flash:free",
]

GIFT_CATEGORIES = [
    "Kauneus & Tuoksut",
    "Koti & Sisustus",
    "Korut & Asusteet",
    "Lelut & Pelit",
    "Kirjat & Media",
    "Vaatteet & Muoti",
    "Elektroniikka & Gadgetit",
    "Urheilu & Ulkoilu",
    "Lapset & Vauvat",
    "Lemmikit",
    "Ruoka & Herkut",
    "Ei sovellu lahjaksi",
    "Tuntematon",
]

PROMPT = """You are a product categorizer for a Finnish gift recommendation website.

For each product, classify it into ONE of these gift categories:
- Kauneus & Tuoksut (beauty, cosmetics, perfumes, skincare, haircare)
- Koti & Sisustus (home decor, furniture, candles, lighting, kitchenware, garden)
- Korut & Asusteet (jewelry, watches, accessories, bags, wallets)
- Lelut & Pelit (toys, games, puzzles, hobby items)
- Kirjat & Media (books, audiobooks, music, movies, art supplies, stationery)
- Vaatteet & Muoti (clothing, shoes, fashion, hats, swimwear)
- Elektroniikka & Gadgetit (electronics, gadgets, headphones, smart home)
- Urheilu & Ulkoilu (sports, outdoor, fitness, camping)
- Lapset & Vauvat (kids, baby products, children's items)
- Lemmikit (pet products, dog, cat, small animals)
- Ruoka & Herkut (food, drinks, sweets, coffee, tea)
- Ei sovellu lahjaksi (cables, cartridges, replacement parts, services, industrial tools)
- Tuntematon (unclear, numeric codes, meaningless text)

Products to classify:
{products}

Respond with ONLY a valid JSON object mapping each product ID to a gift category. Example:
{{"12345": "Kauneus & Tuoksut", "67890": "Ei sovellu lahjaksi"}}"""


def get_random_products(n: int) -> list[dict]:
    """Get n random products from database."""
    conn = sqlite3.connect('data/products.db')
    cur = conn.cursor()

    cur.execute('''
        SELECT id, name, category, price, brand
        FROM products
        WHERE in_stock = 1 AND name IS NOT NULL
        ORDER BY RANDOM()
        LIMIT ?
    ''', (n,))

    products = []
    for row in cur.fetchall():
        products.append({
            'id': row[0],
            'name': (row[1] or '')[:80],
            'category': (row[2] or '')[:50],
            'price': row[3],
            'brand': row[4] or ''
        })

    conn.close()
    return products


def format_products_for_prompt(products: list[dict]) -> str:
    """Format products for the LLM prompt."""
    lines = []
    for p in products:
        lines.append(f"ID {p['id']}: {p['name']} (Category: {p['category']}, Brand: {p['brand']}, Price: {p['price']}€)")
    return "\n".join(lines)


def call_llm(model_name: str, products: list[dict]) -> dict:
    """Call LLM and return parsed mappings."""
    products_text = format_products_for_prompt(products)
    prompt = PROMPT.format(products=products_text)

    start_time = time.time()

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_name,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
            },
            timeout=120,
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

    except Exception as e:
        return {"error": str(e), "time": time.time() - start_time}


def test_batch(model_name: str, products: list[dict]) -> dict:
    """Test a model with products."""
    print(f"\n  Batch size {len(products)}: ", end="", flush=True)

    result = call_llm(model_name, products)

    if "error" in result and "mappings" not in result:
        print(f"ERROR - {result.get('error', '')[:50]}")
        return result

    mappings = result.get("mappings", {})
    valid = sum(1 for v in mappings.values() if v in GIFT_CATEGORIES)
    print(f"{len(mappings)}/{len(products)} mapped, {valid} valid, {result['time']:.1f}s")

    return {"mappings": mappings, "time": result["time"], "products": products}


def main():
    if not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY not set")
        return

    # Get random products
    print("Fetching random products...")
    products_50 = get_random_products(50)
    products_10 = products_50[:10]

    print(f"\nTest products sample:")
    for p in products_10[:5]:
        print(f"  {p['id']}: {p['name'][:50]}... ({p['category'][:30]})")

    all_results = {}

    for model in MODELS:
        print(f"\n{'='*60}")
        print(f"Model: {model}")
        print('='*60)

        all_results[model] = {}

        # Test batch of 10
        all_results[model][10] = test_batch(model, products_10)
        time.sleep(2)

        # Test batch of 50
        all_results[model][50] = test_batch(model, products_50)
        time.sleep(2)

    # Show detailed results
    print(f"\n{'='*60}")
    print("DETAILED RESULTS (batch 10)")
    print('='*60)

    for model in MODELS:
        print(f"\n{model.split('/')[1]}:")
        result = all_results[model].get(10, {})
        mappings = result.get("mappings", {})
        products = result.get("products", [])

        for p in products:
            pid = str(p['id'])
            gift_cat = mappings.get(pid, "NOT MAPPED")
            print(f"  {gift_cat:25} <- {p['name'][:45]}")

    # Consistency check
    print(f"\n{'='*60}")
    print("CONSISTENCY CHECK (same 10 products)")
    print('='*60)

    model1, model2 = MODELS
    m1_mappings = all_results[model1].get(10, {}).get("mappings", {})
    m2_mappings = all_results[model2].get(10, {}).get("mappings", {})

    matches = 0
    for p in products_10:
        pid = str(p['id'])
        v1 = m1_mappings.get(pid, "?")
        v2 = m2_mappings.get(pid, "?")
        match = "✓" if v1 == v2 else "✗"
        if v1 == v2:
            matches += 1
        print(f"  {match} {p['name'][:35]:35} | {v1[:20]:20} | {v2[:20]}")

    print(f"\nAgreement: {matches}/{len(products_10)} ({100*matches/len(products_10):.0f}%)")

    # Category distribution for batch 50
    print(f"\n{'='*60}")
    print("CATEGORY DISTRIBUTION (batch 50)")
    print('='*60)

    for model in MODELS:
        print(f"\n{model.split('/')[1]}:")
        mappings = all_results[model].get(50, {}).get("mappings", {})

        dist = {}
        for v in mappings.values():
            dist[v] = dist.get(v, 0) + 1

        for cat, count in sorted(dist.items(), key=lambda x: -x[1]):
            bar = "█" * count
            print(f"  {cat:25} {count:2} {bar}")


if __name__ == "__main__":
    main()
