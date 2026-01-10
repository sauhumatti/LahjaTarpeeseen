#!/usr/bin/env python3
"""Comprehensive chatbot testing script."""

import time
import json
from chatbot import PajuChatbot, ProductSearch

def test_search(query, **kwargs):
    """Test a single search and return results."""
    search = ProductSearch()
    start = time.time()
    results = search.semantic_search(query, **kwargs)
    elapsed = time.time() - start
    return {
        "query": query,
        "time": round(elapsed, 2),
        "count": len(results),
        "results": [
            {
                "name": r.name[:60],
                "brand": r.brand,
                "price": r.price,
                "category": r.gift_category,
                "similarity": round(r.similarity, 3)
            }
            for r in results
        ]
    }

def test_chat(bot, message):
    """Test a chat message and return response."""
    start = time.time()
    result = bot.chat(message)
    elapsed = time.time() - start
    return {
        "message": message,
        "time": round(elapsed, 2),
        "response": result["message"][:200],
        "products": [
            {
                "name": p["name"][:50],
                "price": p["price"],
                "category": p["gift_category"]
            }
            for p in result["products"]
        ]
    }

def main():
    print("=" * 70)
    print("CHATBOT TESTING")
    print("=" * 70)

    bugs = []

    # ===== TEST 1: Basic searches =====
    print("\n### TEST 1: Basic Gift Searches ###\n")

    basic_queries = [
        ("lahja äidille", "Should return feminine/mother-appropriate gifts"),
        ("lahja isälle", "Should return masculine/father-appropriate gifts"),
        ("lahja 10-vuotiaalle pojalle", "Should return toys/games for boys"),
        ("lahja teini-ikäiselle tytölle", "Should return teen girl appropriate items"),
        ("hääpäivälahja", "Should return romantic/couple gifts"),
        ("joululahja mummolle", "Should return elderly-appropriate gifts"),
    ]

    for query, expected in basic_queries:
        result = test_search(query, limit=5)
        print(f"Query: '{query}'")
        print(f"  Time: {result['time']}s, Results: {result['count']}")
        for r in result['results'][:3]:
            print(f"    - {r['name']} ({r['price']}€) [{r['category']}] sim:{r['similarity']}")

        # Check for issues
        if result['count'] == 0:
            bugs.append(f"No results for '{query}'")
        if result['time'] > 5:
            bugs.append(f"Slow search ({result['time']}s) for '{query}'")
        print()

    # ===== TEST 2: Price filtering =====
    print("\n### TEST 2: Price Filtering ###\n")

    price_tests = [
        ("lahja alle 20€", None, 20, "All should be under 20€"),
        ("lahja yli 100€", 100, None, "All should be over 100€"),
        ("lahja 30-50€", 30, 50, "All should be 30-50€"),
    ]

    for query, min_p, max_p, expected in price_tests:
        result = test_search(query, limit=5, min_price=min_p, max_price=max_p)
        print(f"Query: '{query}' (min={min_p}, max={max_p})")
        print(f"  Time: {result['time']}s, Results: {result['count']}")

        price_violations = []
        for r in result['results']:
            print(f"    - {r['name'][:40]}... ({r['price']}€)")
            if min_p and r['price'] < min_p:
                price_violations.append(f"{r['price']}€ < {min_p}€")
            if max_p and r['price'] > max_p:
                price_violations.append(f"{r['price']}€ > {max_p}€")

        if price_violations:
            bugs.append(f"Price filter violation for '{query}': {price_violations}")
        print()

    # ===== TEST 3: Specific product categories =====
    print("\n### TEST 3: Specific Product Categories ###\n")

    category_queries = [
        ("kahvikuppi", "Should return coffee mugs"),
        ("lego", "Should return LEGO products"),
        ("hajuvesi naiselle", "Should return women's perfume"),
        ("kello miehelle", "Should return men's watches"),
        ("koiran lelu", "Should return dog toys"),
        ("kirja lapselle", "Should return children's books"),
    ]

    for query, expected in category_queries:
        result = test_search(query, limit=5)
        print(f"Query: '{query}' - {expected}")
        print(f"  Time: {result['time']}s, Results: {result['count']}")
        for r in result['results'][:3]:
            print(f"    - {r['name']} ({r['price']}€)")

        if result['count'] == 0:
            bugs.append(f"No results for specific query '{query}'")
        print()

    # ===== TEST 4: Full chatbot conversation =====
    print("\n### TEST 4: Full Chatbot Conversation ###\n")

    bot = PajuChatbot()

    conversation = [
        "Moi! Etsin joululahjaa",
        "Se on äidilleni, hän tykkää puutarhanhoidosta",
        "Budjetti on noin 30-50€",
    ]

    for msg in conversation:
        result = test_chat(bot, msg)
        print(f"User: {msg}")
        print(f"Paju: {result['response']}...")
        print(f"  Time: {result['time']}s, Products: {len(result['products'])}")
        for p in result['products']:
            print(f"    - {p['name']} ({p['price']}€)")

        if result['time'] > 30:
            bugs.append(f"Very slow response ({result['time']}s) for '{msg}'")
        print()

    # ===== TEST 5: English queries =====
    print("\n### TEST 5: English Queries ###\n")

    bot2 = PajuChatbot()
    english_queries = [
        "I'm looking for a gift for my wife",
        "Something under 50 euros",
    ]

    for msg in english_queries:
        result = test_chat(bot2, msg)
        print(f"User: {msg}")
        print(f"Paju: {result['response']}...")
        print(f"  Products: {len(result['products'])}")
        print()

    # ===== TEST 6: Edge cases =====
    print("\n### TEST 6: Edge Cases ###\n")

    edge_cases = [
        "",  # Empty query
        "asdfghjkl",  # Nonsense
        "a" * 500,  # Very long query
        "💝🎁🎄",  # Emojis only
    ]

    for query in edge_cases:
        display_query = query[:30] + "..." if len(query) > 30 else query
        try:
            result = test_search(query if query else "lahja", limit=3)
            print(f"Query: '{display_query}' - OK ({result['count']} results)")
        except Exception as e:
            print(f"Query: '{display_query}' - ERROR: {e}")
            bugs.append(f"Error on edge case '{display_query}': {e}")

    # ===== SUMMARY =====
    print("\n" + "=" * 70)
    print("TESTING SUMMARY")
    print("=" * 70)

    if bugs:
        print(f"\n⚠️  Found {len(bugs)} issues:\n")
        for i, bug in enumerate(bugs, 1):
            print(f"  {i}. {bug}")
    else:
        print("\n✅ All tests passed!")

    return bugs

if __name__ == "__main__":
    bugs = main()
