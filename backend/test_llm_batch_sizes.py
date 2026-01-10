#!/usr/bin/env python3
"""Test LLM models with different batch sizes for consistency."""

import os
import json
import requests
import time

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')

MODELS = [
    "nvidia/nemotron-3-nano-30b-a3b:free",
    "xiaomi/mimo-v2-flash:free",
]

ALL_CATEGORIES = [
    "Koti & Harrastus",
    "Puhelin Kannet ja kotelot",
    "Mustepatruunat vaerikasetit ja lisaevarusteet",
    "Pelit",
    "Vaatteet - Takit & Liivit",
    "Fiction",
    "Valaisimet",
    "Children",
    "Meikit - Kasvot - Meikkivoiteet",
    "Verkkokaapelit",
    "Romance",
    "Tyoekalut",
    "Meikki - Meikkipohja - Meikkivoiteet",
    "Juoksu - Kengät",
    "Palvelu ja tuki",
    "Kuulokkeet",
    "Koirat",
    "Elektroniikka - Tarvikkeet Puhelimet & Tabletit - Puhelintarvikkeet - Matkapuhelinkaapelit - Tarvikkeet",
    "Smart Home Aelykoti",
    "Vaatteet - Housut & Shortsit",
    "188",
    "simple",
    "Parfyymit Tuoksut",
    "Jaerjestelmaen lisaevarusteet",
    "Seinaekiinnitys AV kannattimet AV kalusteet",
    "Kirjoitus ja piirustustarvikkeet",
    "Meikit - Huulet - Huulipunat",
    "Pipo",
    "Crime",
    "Hem - Naamiaiset - Naamiaisasut - Lasten Asut",
    "Non-Fiction",
    "Hem - Naamiaiset - Naamiaisasut - Naisten Asut",
    "IT - Tarvikkeet - Tulostimien tarvikkeet - Tulostinvärit - Musteet",
    "Hiukset - Hiustenhoito - Shampoo & Hoitoaine - Shampoo",
    "Housut",
    "IT - Tarvikkeet - Tulostimien tarvikkeet - Tulostinvärit - Värikasetit",
    "Paita",
    "Puhelintarvikkeet Naeytoensuojat",
    "Luovat leikit",
    "Fanituotteet",
    "Kasvojen hoito",
    "Pelit lisaevarusteet",
    "Hem - Naamiaiset - Naamiaisasut - Miesten Asut",
    "USB kaapelit",
    "213",
    "Meikki - Huulet - Huulipunat",
    "Puhelin Muut lisaevarusteet",
    "Tuoksut - Naisten tuoksut - Eau de Parfum",
    "Paperit valokuvapaperit ja tarrat",
    "Naeyttoe",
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
]

PROMPT = """You are a product categorizer for a Finnish gift recommendation website.

Classify each product category into ONE of these gift categories:
- Kauneus & Tuoksut (beauty, cosmetics, perfumes, skincare, haircare)
- Koti & Sisustus (home decor, furniture, candles, lighting)
- Korut & Asusteet (jewelry, watches, accessories, bags)
- Lelut & Pelit (toys, games, puzzles)
- Kirjat & Media (books, audiobooks, music, movies, fiction, non-fiction)
- Vaatteet & Muoti (clothing, shoes, fashion, hats)
- Elektroniikka & Gadgetit (electronics, gadgets, headphones, smart home)
- Urheilu & Ulkoilu (sports, outdoor, fitness, running)
- Lapset & Vauvat (kids, baby products, children's costumes)
- Lemmikit (pet products, dogs, cats)
- Ruoka & Herkut (food, drinks, sweets)
- Ei sovellu lahjaksi (cables, cartridges, parts, services, unknown, numbers only)

Input categories to classify:
{categories}

Respond with ONLY a valid JSON object mapping each input category to exactly one gift category. No explanations."""


def call_llm(model_name: str, categories: list[str]) -> dict:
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
            return {"mappings": result, "time": elapsed}
        else:
            return {"error": "No JSON found", "time": elapsed, "raw": content}

    except Exception as e:
        return {"error": str(e), "time": time.time() - start_time}


def test_batch_size(model_name: str, batch_size: int) -> dict:
    """Test a model with a specific batch size."""
    categories = ALL_CATEGORIES[:batch_size]
    print(f"\n  Batch size {batch_size}: ", end="", flush=True)

    result = call_llm(model_name, categories)

    if "error" in result and "mappings" not in result:
        print(f"ERROR - {result['error'][:50]}")
        return result

    mappings = result.get("mappings", {})
    valid = sum(1 for v in mappings.values() if v in GIFT_CATEGORIES)
    print(f"{len(mappings)}/{batch_size} mapped, {valid} valid, {result['time']:.1f}s")

    return result


def main():
    if not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY not set")
        return

    batch_sizes = [10, 50]

    all_results = {}

    for model in MODELS:
        print(f"\n{'='*60}")
        print(f"Model: {model}")
        print('='*60)

        all_results[model] = {}

        for batch_size in batch_sizes:
            all_results[model][batch_size] = test_batch_size(model, batch_size)
            time.sleep(2)

    # Compare consistency for overlapping categories (first 10)
    print(f"\n{'='*60}")
    print("CONSISTENCY CHECK (first 10 categories)")
    print('='*60)

    first_10 = ALL_CATEGORIES[:10]

    for model in MODELS:
        print(f"\n{model}:")

        results_10 = all_results[model].get(10, {}).get("mappings", {})
        results_50 = all_results[model].get(50, {}).get("mappings", {})

        if not results_10 or not results_50:
            print("  Missing results, skipping")
            continue

        matches = 0
        differences = []

        for cat in first_10:
            val_10 = results_10.get(cat, "MISSING")
            val_50 = results_50.get(cat, "MISSING")

            if val_10 == val_50:
                matches += 1
            else:
                differences.append(f"  - {cat[:30]}: batch10='{val_10}' vs batch50='{val_50}'")

        print(f"  Consistency: {matches}/{len(first_10)} ({100*matches/len(first_10):.0f}%)")
        if differences:
            print("  Differences:")
            for d in differences:
                print(d)

    # Show full mapping for 50-batch
    print(f"\n{'='*60}")
    print("FULL MAPPINGS (batch size 50)")
    print('='*60)

    for model in MODELS:
        print(f"\n{model}:")
        mappings = all_results[model].get(50, {}).get("mappings", {})
        for cat, gift_cat in sorted(mappings.items(), key=lambda x: x[1]):
            print(f"  {gift_cat:25} <- {cat[:50]}")


if __name__ == "__main__":
    main()
