#!/usr/bin/env python3
"""Test free LLM models for category classification quality."""

import os
import json
import requests
import time

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')

MODELS = [
    "nvidia/nemotron-3-nano-30b-a3b:free",
    "xiaomi/mimo-v2-flash:free",
    "openai/gpt-oss-120b:free",
]

TEST_CATEGORIES = [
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
    "Parfyymit Tuoksut",
    "Kirjoitus ja piirustustarvikkeet",
    "Meikit - Huulet - Huulipunat",
    "Pipo",
    "Hem - Naamiaiset - Naamiaisasut - Lasten Asut",
    "188",
    "simple",
    "Koirat",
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
- Kauneus & Tuoksut (beauty, cosmetics, perfumes, skincare)
- Koti & Sisustus (home decor, furniture, candles, lighting)
- Korut & Asusteet (jewelry, watches, accessories, bags)
- Lelut & Pelit (toys, games, puzzles)
- Kirjat & Media (books, audiobooks, music, movies)
- Vaatteet & Muoti (clothing, shoes, fashion)
- Elektroniikka & Gadgetit (electronics, gadgets, headphones)
- Urheilu & Ulkoilu (sports, outdoor, fitness)
- Lapset & Vauvat (kids, baby products)
- Lemmikit (pet products)
- Ruoka & Herkut (food, drinks, sweets)
- Ei sovellu lahjaksi (cables, cartridges, parts, services, unknown)

Input categories to classify:
{categories}

Respond with ONLY a JSON object mapping each input category to a gift category. Example:
{{"Parfyymit Tuoksut": "Kauneus & Tuoksut", "Verkkokaapelit": "Ei sovellu lahjaksi"}}
"""

def test_model(model_name: str, categories: list[str]) -> dict:
    """Test a model with the given categories."""
    print(f"\n{'='*60}")
    print(f"Testing: {model_name}")
    print('='*60)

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
            timeout=60,
        )

        elapsed = time.time() - start_time

        if response.status_code != 200:
            print(f"ERROR: {response.status_code}")
            print(response.text)
            return {"error": response.text, "time": elapsed}

        data = response.json()
        content = data['choices'][0]['message']['content']

        print(f"Time: {elapsed:.2f}s")
        print(f"\nRaw response:\n{content[:1500]}")

        # Try to parse JSON from response
        try:
            # Find JSON in response
            start = content.find('{')
            end = content.rfind('}') + 1
            if start >= 0 and end > start:
                json_str = content[start:end]
                result = json.loads(json_str)
                print(f"\nParsed {len(result)} mappings")
                return {"mappings": result, "time": elapsed, "raw": content}
            else:
                print("No JSON found in response")
                return {"error": "No JSON found", "time": elapsed, "raw": content}
        except json.JSONDecodeError as e:
            print(f"JSON parse error: {e}")
            return {"error": str(e), "time": elapsed, "raw": content}

    except Exception as e:
        elapsed = time.time() - start_time
        print(f"Exception: {e}")
        return {"error": str(e), "time": elapsed}


def main():
    if not OPENROUTER_API_KEY:
        print("ERROR: OPENROUTER_API_KEY not set")
        return

    print("Testing LLM models for category classification")
    print(f"Categories to classify: {len(TEST_CATEGORIES)}")

    results = {}
    for model in MODELS:
        results[model] = test_model(model, TEST_CATEGORIES)
        time.sleep(2)  # Rate limit between models

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    for model, result in results.items():
        print(f"\n{model}:")
        if "error" in result and "mappings" not in result:
            print(f"  ERROR: {result['error'][:100]}")
        else:
            mappings = result.get("mappings", {})
            print(f"  Time: {result['time']:.2f}s")
            print(f"  Mappings: {len(mappings)}/{len(TEST_CATEGORIES)}")

            # Check quality
            valid = sum(1 for v in mappings.values() if v in GIFT_CATEGORIES)
            print(f"  Valid categories: {valid}/{len(mappings)}")


if __name__ == "__main__":
    main()
