#!/usr/bin/env python3
"""Lahti 🦔 - Gift recommendation chatbot with semantic search using Qdrant."""

import os
import json
import requests
import sqlite3
import re
from typing import Optional
from dataclasses import dataclass

OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY')
CHAT_MODEL = "google/gemini-2.0-flash-001"
EMBEDDING_MODEL = "qwen/qwen3-embedding-8b"
DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'products.db')
QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "products"


@dataclass
class Product:
    id: int
    name: str
    brand: str
    category: str
    gift_category: str
    price: float
    image_url: str
    product_url: str
    tracking_url: str
    description: str
    similarity: float = 0.0


def get_embedding(text: str) -> list[float]:
    """Get embedding for a single text."""
    response = requests.post(
        "https://openrouter.ai/api/v1/embeddings",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": EMBEDDING_MODEL,
            "input": [text],
        },
        timeout=30,
    )

    if response.status_code != 200:
        raise Exception(f"Embedding API error: {response.status_code}")

    data = response.json()
    return data['data'][0]['embedding']


class ProductSearch:
    """Product search using Qdrant for fast vector similarity."""

    def __init__(self):
        self.qdrant_url = QDRANT_URL
        self.collection = COLLECTION_NAME
        self.conn = sqlite3.connect(DB_PATH)

    def semantic_search(
        self,
        query: str,
        limit: int = 3,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        gift_category: Optional[str] = None
    ) -> list[Product]:
        """Search products by semantic similarity using Qdrant."""

        # Get query embedding
        query_embedding = get_embedding(query)

        # Build Qdrant filter for price
        must_conditions = []
        if min_price is not None:
            must_conditions.append({
                "key": "price",
                "range": {"gte": min_price}
            })
        if max_price is not None:
            must_conditions.append({
                "key": "price",
                "range": {"lte": max_price}
            })

        filter_obj = None
        if must_conditions:
            filter_obj = {"must": must_conditions}

        # Query Qdrant
        search_body = {
            "vector": query_embedding,
            "limit": min(100, limit * 10),  # Get extra for filtering
            "with_payload": True
        }
        if filter_obj:
            search_body["filter"] = filter_obj

        response = requests.post(
            f"{self.qdrant_url}/collections/{self.collection}/points/search",
            json=search_body,
            timeout=30
        )

        if response.status_code != 200:
            raise Exception(f"Qdrant search error: {response.status_code} - {response.text}")

        results = response.json()['result']

        if not results:
            return []

        product_ids = [r['id'] for r in results]
        scores = {r['id']: r['score'] for r in results}

        # Get full product details from SQLite
        cur = self.conn.cursor()
        placeholders = ','.join('?' * len(product_ids))

        cur.execute(f'''
            SELECT p.id, p.name, p.brand, p.category, cm.gift_category,
                   p.price, p.image_url, p.product_url, p.tracking_url, p.description
            FROM products p
            LEFT JOIN category_mappings cm ON p.category = cm.original_category
            WHERE p.id IN ({placeholders})
              AND p.in_stock = 1
        ''', product_ids)

        # Create product lookup
        product_data = {row[0]: row for row in cur.fetchall()}

        # Build result list with similarity scores, preserving Qdrant order
        products = []
        for pid in product_ids:
            if pid not in product_data:
                continue

            row = product_data[pid]

            # Filter by gift category if specified
            if gift_category and row[4] != gift_category:
                continue

            similarity = scores.get(pid, 0.0)

            products.append(Product(
                id=row[0],
                name=row[1],
                brand=row[2] or "",
                category=row[3] or "",
                gift_category=row[4] or "",
                price=row[5] or 0.0,
                image_url=row[6] or "",
                product_url=row[7] or "",
                tracking_url=row[8] or "",
                description=row[9] or "",
                similarity=similarity
            ))

            if len(products) >= limit:
                break

        return products


class LahtiChatbot:
    """Lahti 🦔 - A friendly hedgehog gift recommendation assistant."""

    def __init__(self):
        self.search = ProductSearch()
        self.conversation_history = []

        self.system_prompt = """Olet Lahti 🦔, ystävällinen piikkisika-lahja-avustaja.

Tehtäväsi on auttaa käyttäjiä löytämään sopivia lahjoja. Olet:
- Iloinen ja avulias
- Vastaat samalla kielellä kuin käyttäjä (suomi/englanti)
- Pidät vastauksesi lyhyinä ja ytimekkäinä (max 2-3 lausetta + tuotesuositukset)
- Käytät satunnaisesti piikkisika-aiheisia sanaleikkejä

Kun saat tuotehakutuloksia, esittele TOP 3 parasta vaihtoehtoa lyhyesti.
Mainitse tuotteen nimi, hinta ja miksi se sopisi lahjaksi.

Jos et löydä sopivia tuotteita, ehdota vaihtoehtoisia hakuehtoja."""

    def _extract_price_range(self, message: str) -> tuple[Optional[float], Optional[float]]:
        """Extract price constraints from message."""
        message_lower = message.lower()

        # Pattern: "alle X€" or "under X€"
        under_match = re.search(r'(?:alle|under|max|korkeintaan)\s*(\d+)\s*€?', message_lower)
        if under_match:
            return None, float(under_match.group(1))

        # Pattern: "yli X€" or "over X€"
        over_match = re.search(r'(?:yli|over|min|vähintään)\s*(\d+)\s*€?', message_lower)
        if over_match:
            return float(over_match.group(1)), None

        # Pattern: "X-Y€" or "X€ - Y€"
        range_match = re.search(r'(\d+)\s*€?\s*[-–]\s*(\d+)\s*€?', message_lower)
        if range_match:
            return float(range_match.group(1)), float(range_match.group(2))

        return None, None

    def chat(self, user_message: str) -> dict:
        """Process a chat message and return response with product recommendations."""

        # Extract price constraints
        min_price, max_price = self._extract_price_range(user_message)

        # Search for products
        products = self.search.semantic_search(
            query=user_message,
            limit=3,
            min_price=min_price,
            max_price=max_price
        )

        # Build context with product info
        product_context = ""
        if products:
            product_context = "\n\nLöydetyt tuotteet:\n"
            for i, p in enumerate(products, 1):
                product_context += f"{i}. {p.name} ({p.brand}) - {p.price:.2f}€ - {p.gift_category}\n"

        # Add to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_message + product_context
        })

        # Generate response
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": CHAT_MODEL,
                "messages": [
                    {"role": "system", "content": self.system_prompt},
                    *self.conversation_history[-10:]  # Keep last 10 messages
                ],
                "max_tokens": 500,
                "temperature": 0.7,
            },
            timeout=60,
        )

        if response.status_code != 200:
            raise Exception(f"Chat API error: {response.status_code}")

        assistant_message = response.json()['choices'][0]['message']['content']

        # Add assistant response to history
        self.conversation_history.append({
            "role": "assistant",
            "content": assistant_message
        })

        return {
            "message": assistant_message,
            "products": [
                {
                    "id": p.id,
                    "name": p.name,
                    "brand": p.brand,
                    "price": p.price,
                    "image_url": p.image_url,
                    "product_url": p.tracking_url or p.product_url,
                    "gift_category": p.gift_category,
                    "similarity": round(p.similarity, 3)
                }
                for p in products
            ]
        }

    def reset(self):
        """Reset conversation history."""
        self.conversation_history = []


# Test
if __name__ == "__main__":
    import time

    print("Testing Qdrant-based chatbot...")
    bot = LahtiChatbot()

    start = time.time()
    result = bot.chat("Etsin lahjaa vaimolleni")
    elapsed = time.time() - start

    print(f"\nResponse time: {elapsed:.2f}s")
    print(f"\nMessage: {result['message'][:200]}...")
    print(f"\nProducts found: {len(result['products'])}")
    for p in result['products']:
        print(f"  - {p['name'][:50]}... ({p['price']}€) - similarity: {p['similarity']}")
